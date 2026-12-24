# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Parity check: legacy vs lakehouse
# MAGIC Compares schema, row counts, sums and column checksums. The job fails if a single cell is different.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "encompass")
dbutils.widgets.dropdown("simulate_defect", "no", ["no", "yes"])

import csv
from collections import defaultdict

from pyspark.sql import functions as F

from encompass.config import Config
from encompass.delta_ops import ReconciliationError, write_table
from encompass.validation import TABLE_PAIRS, compare, row_differences, schema_check

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

legacy_schema = defaultdict(list)
with open(os.path.abspath("../data/legacy_baseline/_schema.csv"), encoding="utf-8") as f:
    for row in csv.DictReader(f):
        legacy_schema[row["table_name"]].append((row["column_name"], row["data_type"]))

results, failed_tables = [], []
for legacy_name, (new_name, keys) in TABLE_PAIRS.items():
    legacy_df, new_df = spark.table(cfg.table("legacy", legacy_name)), spark.table(cfg.table("lakehouse", new_name))
    if dbutils.widgets.get("simulate_defect") == "yes" and legacy_name == "rpt_asset_status":
        # A typical migration mistake: the threshold was written as 25 % instead of 20 %
        new_df = new_df.withColumn("asset_status", F.when((F.col("asset_status") == "OK") & (F.col("battery_pct") < 25), "LOW_BATTERY").otherwise(F.col("asset_status")))
    schema_rows = schema_check(legacy_name, legacy_schema[legacy_name], new_df)
    data_rows = compare(legacy_name, legacy_df, new_df, keys) if all(r[-1] for r in schema_rows) else []
    rows = schema_rows + data_rows
    results += rows
    bad = [r for r in rows if not r[-1]]
    print(f"{'PASS' if not bad else 'FAIL'}  {legacy_name:30} -> {new_name:32} {len(rows)} checks, {len(bad)} failed")
    if bad:
        failed_tables.append(legacy_name)
        for r in bad:
            print(f"      {r[1]}: {r[2]}  legacy={r[3]}  lakehouse={r[4]}")
        if data_rows:
            display(row_differences(legacy_df, new_df, keys).orderBy("row_key"))

# COMMAND ----------

report = spark.createDataFrame(
    [(t, level, item, old, new, "PASS" if ok else "FAIL") for t, level, item, old, new, ok in results],
    "table_name string, check_level string, item string, legacy_value string, lakehouse_value string, status string",
).withColumn("checked_at", F.current_timestamp())
write_table(report, cfg.table("validation", "parity_results"), mode="append")

display(report.groupBy("table_name", "check_level", "status").count().orderBy("table_name", "check_level"))

# COMMAND ----------

if failed_tables:
    raise ReconciliationError("Lakehouse and legacy results differ in: " + ", ".join(failed_tables))
print(f"Parity confirmed: {len(results)} checks passed for {len(TABLE_PAIRS)} tables")
