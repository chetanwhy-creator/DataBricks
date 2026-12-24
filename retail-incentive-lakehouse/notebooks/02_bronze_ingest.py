# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Bronze: Auto Loader
# MAGIC One Bronze table per source. Data is stored as received, with source file and ingestion time.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")

from retail import ingest
from retail.config import Config
from retail.schemas import SOURCES

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

for name, (file_format, columns) in SOURCES.items():
    ingest.ingest_files(
        spark,
        source_dir=cfg.landing,
        target=cfg.table("bronze", name),
        checkpoint=f"{cfg.checkpoints}/{name}",
        file_format=file_format,
        columns=columns,
        file_filter=f"{name}.{file_format}",
    )
    print(f"{name:20} {spark.table(cfg.table('bronze', name)).count():>7} rows in Bronze")
