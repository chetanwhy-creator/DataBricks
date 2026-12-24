# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Load the legacy results
# MAGIC Loads what the old PostgreSQL jobs produced for the same input. These tables are the baseline for the comparison.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "encompass")

import csv
from collections import defaultdict

from pyspark.sql import functions as F

from encompass.config import Config
from encompass.delta_ops import write_table
from encompass.validation import SPARK_TYPE, TABLE_PAIRS

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
BASELINE = os.path.abspath("../data/legacy_baseline")

# COMMAND ----------

# _schema.csv was exported from the PostgreSQL information_schema: it is the real legacy schema.
legacy_schema = defaultdict(list)
with open(f"{BASELINE}/_schema.csv", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        legacy_schema[row["table_name"]].append((row["column_name"], row["data_type"]))

for table in TABLE_PAIRS:
    with open(f"{BASELINE}/{table}.csv", encoding="utf-8") as f:
        rows = [tuple(v if v != "" else None for v in r) for r in list(csv.reader(f))[1:]]
    columns = legacy_schema[table]
    df = spark.createDataFrame(rows, ", ".join(f"{c} string" for c, _ in columns))
    df = df.select(*[F.col(c).cast(SPARK_TYPE[t]).alias(c) for c, t in columns])
    write_table(df, cfg.table("legacy", table))
    print(f"{table:30} {len(rows):>5} rows")
