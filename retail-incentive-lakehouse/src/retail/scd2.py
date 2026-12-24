"""Slowly Changing Dimension Type 2 with a single Delta MERGE.

SCD2 keeps history: when a retailer moves to another distributor the old row is closed
(effective_to is filled, is_current = false) and a new row is opened. Payouts for January
can then always be calculated with the hierarchy that was valid in January.
"""
import uuid

from pyspark.sql import functions as F

from .delta_ops import write_table

OPEN_END = "9999-12-31"


def stage(snapshot, key, tracked, effective_from):
    return (
        snapshot.select(key, *tracked)
        .withColumn("row_hash", F.sha2(F.concat_ws("|", *[F.coalesce(F.col(c).cast("string"), F.lit("~")) for c in tracked]), 256))
        .withColumn("effective_from", F.lit(effective_from).cast("date"))
        .withColumn("effective_to", F.lit(OPEN_END).cast("date"))
        .withColumn("is_current", F.lit(True))
    )


def last_change(spark, target):
    """Date of the latest change already stored in the dimension."""
    closed = F.when(~F.col("is_current"), F.date_add("effective_to", 1))
    return spark.table(target).agg(F.max(F.greatest(F.col("effective_from"), F.coalesce(closed, F.col("effective_from"))))).first()[0]


def apply_scd2(spark, snapshot, target, key, tracked, effective_from):
    """snapshot is the complete list of records for the period; a missing key means it was closed.

    Snapshots older than the latest stored change are skipped. This makes a replay after a crash
    harmless, and an old file that is sent again by mistake cannot rewrite history.
    """
    incoming = stage(snapshot, key, tracked, effective_from)
    if not spark.catalog.tableExists(target):
        write_table(incoming.limit(0), target)
    latest = last_change(spark, target)
    if latest is not None and effective_from < str(latest):
        return

    current = spark.table(target).where("is_current").select(F.col(key).alias("_k"), F.col("row_hash").alias("_old_hash"))
    changed = incoming.join(current, F.col(key) == F.col("_k")).where("row_hash <> _old_hash").select(*incoming.columns)

    # A changed record is needed twice: once to close the old row (merge_key = key)
    # and once to insert the new row (merge_key = NULL never matches, so MERGE inserts it).
    staged = incoming.withColumn("merge_key", F.col(key)).unionByName(changed.withColumn("merge_key", F.lit(None).cast("string")))
    view = "scd2_" + uuid.uuid4().hex
    staged.createOrReplaceTempView(view)
    columns = incoming.columns
    spark.sql(f"""
        MERGE INTO {target} t USING {view} s
        ON t.{key} = s.merge_key AND t.is_current = true
        WHEN MATCHED AND t.row_hash <> s.row_hash THEN
            UPDATE SET effective_to = date_sub(s.effective_from, 1), is_current = false
        WHEN NOT MATCHED THEN
            INSERT ({', '.join(columns)}) VALUES ({', '.join('s.' + c for c in columns)})
        WHEN NOT MATCHED BY SOURCE AND t.is_current = true THEN
            UPDATE SET effective_to = date_sub(DATE'{effective_from}', 1), is_current = false
    """).collect()
    spark.catalog.dropTempView(view)


def as_of(dimension, on_date):
    """The version of each record that was valid on a given date column or literal."""
    return dimension.where((F.col("effective_from") <= on_date) & (F.col("effective_to") >= on_date))
