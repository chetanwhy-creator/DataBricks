# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Silver: metadata-driven MERGE
# MAGIC Types, checks and merges every table with the same code. Rows that fail go to quarantine, and are tried again on every run.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")

from pyspark.sql import functions as F

from hospital.config import Config
from hospital.delta_ops import get_watermark, merge_upsert, newer_than, set_watermark, write_table
from hospital.tables import TABLES
from hospital.transforms import cast_columns, check_rows, latest_version

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
CONTROL = cfg.table("silver", "pipeline_watermarks")
QUARANTINE = cfg.table("silver", "quarantine")

# COMMAND ----------

# MAGIC %md
# MAGIC **Why quarantine is retried:** an appointment can arrive one day before its patient. On day 1 it is an orphan.
# MAGIC When the patient arrives on day 2 the same row becomes valid, and moves to Silver without manual work.

# COMMAND ----------

audit = []
for name, table in TABLES.items():
    bronze = spark.table(cfg.table("bronze", name))
    new_rows = newer_than(bronze, "_ingested_at", get_watermark(spark, CONTROL, name))
    high_mark = new_rows.agg(F.max("_ingested_at")).first()[0]
    touched = new_rows.select(F.trim(table.key).alias(table.key))
    if spark.catalog.tableExists(QUARANTINE):
        waiting = spark.table(QUARANTINE).where((F.col("table_name") == name) & (F.col("status") == "OPEN"))
        touched = touched.unionByName(waiting.select(F.col("record_key").alias(table.key)))

    # The newest version of every touched key, looked up in the full Bronze history
    typed = cast_columns(bronze, table).join(touched.distinct(), table.key, "left_semi")
    parents = {column: spark.table(cfg.table("silver", parent)).select(TABLES[parent].key) for column, parent in table.parents.items()}
    checked = check_rows(latest_version(typed, table.key), table, parents)

    good = checked.where("size(failure_reasons) = 0").select(*table.columns, "_source_file", F.current_timestamp().alias("processed_at"))
    merge_upsert(spark, good, cfg.table("silver", name), [table.key])

    log = checked.select(
        F.lit(name).alias("table_name"), F.col(table.key).alias("record_key"), F.concat_ws(", ", "failure_reasons").alias("failure_reasons"),
        F.to_json(F.struct(*[F.col(c).cast("string").alias(c) for c in table.columns])).alias("record"),
        F.when(F.size("failure_reasons") > 0, "OPEN").otherwise("RESOLVED").alias("status"), F.current_timestamp().alias("last_checked_at"),
    )
    if spark.catalog.tableExists(QUARANTINE):
        known = spark.table(QUARANTINE).where(F.col("table_name") == name).select("record_key")
        log = log.where("status = 'OPEN'").unionByName(log.where("status = 'RESOLVED'").join(known, "record_key", "left_semi").select(*log.columns))
    else:
        log = log.where("status = 'OPEN'")
    merge_upsert(spark, log, QUARANTINE, ["table_name", "record_key"])
    set_watermark(spark, CONTROL, name, high_mark)

    # Completeness: every key ever received is either in Silver or in open quarantine
    source_keys = bronze.select(F.trim(table.key).alias("k")).distinct()
    silver_keys = spark.table(cfg.table("silver", name)).select(F.col(table.key).alias("k"))
    open_keys = spark.table(QUARANTINE).where((F.col("table_name") == name) & (F.col("status") == "OPEN")).select(F.col("record_key").alias("k"))
    row = (name, source_keys.count(), silver_keys.count(), open_keys.count(), source_keys.join(silver_keys.unionByName(open_keys), "k", "left_anti").count())
    audit.append(row)
    print(f"{row[0]:15} source keys {row[1]:>5} | silver {row[2]:>5} | open quarantine {row[3]:>2} | missing {row[4]}")

write_table(spark.createDataFrame(audit, "table_name string, source_keys long, silver_rows long, open_quarantine long, missing_keys long"),
            cfg.table("silver", "load_audit_latest"))

# COMMAND ----------

display(spark.table(QUARANTINE).select("table_name", "record_key", "failure_reasons", "status").orderBy("status", "table_name", "record_key"))
