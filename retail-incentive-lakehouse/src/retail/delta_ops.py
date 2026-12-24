"""Small helpers around Delta Lake: MERGE, watermarks, audit log."""
import uuid

from pyspark.sql import functions as F

EPOCH = "1900-01-01 00:00:00"


def write_table(df, target, mode="overwrite", partition_by=None):
    writer = df.write.format("delta").mode(mode)
    if mode == "overwrite":
        writer = writer.option("overwriteSchema", "true")
    if partition_by:
        writer = writer.partitionBy(*partition_by)
    writer.saveAsTable(target)


def merge_upsert(spark, source_df, target, keys, insert_only=False, partition_by=None):
    """Idempotent upsert. Running it twice with the same input changes nothing."""
    if not spark.catalog.tableExists(target):
        write_table(source_df.limit(0), target, partition_by=partition_by)
    view = "src_" + uuid.uuid4().hex
    source_df.createOrReplaceTempView(view)
    condition = " AND ".join(f"t.{k} = s.{k}" for k in keys)
    update = "" if insert_only else "WHEN MATCHED THEN UPDATE SET *"
    spark.sql(
        f"MERGE INTO {target} AS t USING {view} AS s ON {condition} "
        f"{update} WHEN NOT MATCHED THEN INSERT *"
    ).collect()
    spark.catalog.dropTempView(view)


# ---------------------------------------------------------------- watermarks
def get_watermark(spark, control_table, pipeline):
    """Highest timestamp already processed by this pipeline step."""
    if not spark.catalog.tableExists(control_table):
        return None
    row = spark.table(control_table).where(F.col("pipeline") == pipeline).agg(F.max("watermark")).first()
    return row[0] if row and row[0] is not None else None


def set_watermark(spark, control_table, pipeline, value):
    """Call this LAST. If a step fails half way, the next run replays the same rows,
    and because the writes are MERGEs the replay is harmless."""
    if value is None:
        return
    src = spark.createDataFrame([(pipeline, value)], "pipeline string, watermark timestamp").withColumn(
        "updated_at", F.current_timestamp()
    )
    merge_upsert(spark, src, control_table, ["pipeline"])


def newer_than(df, column, watermark):
    return df if watermark is None else df.where(F.col(column) > F.lit(watermark))


# ------------------------------------------------------------ reconciliation
class ReconciliationError(Exception):
    """Raised to fail the Databricks Job when source and target disagree."""


def record_checks(spark, checks, log_table):
    """checks: list of (check_name, expected, actual). Appends results to the audit
    table and returns the list of failures. Amounts are compared to the cent."""
    rows = []
    for name, expected, actual in checks:
        expected, actual = float(expected or 0), float(actual or 0)
        rows.append((name, expected, actual, round(actual - expected, 2),
                     "PASS" if abs(actual - expected) < 0.005 else "FAIL"))
    df = spark.createDataFrame(
        rows, "check_name string, expected double, actual double, difference double, status string"
    ).withColumn("checked_at", F.current_timestamp())
    write_table(df, log_table, mode="append")
    for r in rows:
        print(f"{r[4]:4}  {r[0]:<48} expected={r[1]:>16,.2f} actual={r[2]:>16,.2f}")
    return [r for r in rows if r[4] == "FAIL"]
