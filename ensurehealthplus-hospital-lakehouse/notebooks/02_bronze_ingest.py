# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Bronze: Auto Loader
# MAGIC One loop for all eight hospital tables. Rows are stored as received.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")

from hospital import ingest
from hospital.config import Config
from hospital.tables import TABLES

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

for name, table in TABLES.items():
    ingest.ingest_files(
        spark,
        source_dir=f"{cfg.landing}/extracts",
        target=cfg.table("bronze", name),
        checkpoint=f"{cfg.checkpoints}/{name}",
        file_format="csv",
        columns=list(table.columns),
        file_filter=f"{name}.csv",
    )
    print(f"{name:15} {spark.table(cfg.table('bronze', name)).count():>6} rows in Bronze")
