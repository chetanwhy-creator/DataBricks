# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Land the MySQL extract
# MAGIC Delivers the next nightly extract. The files were exported from a real MySQL-compatible database by tools/extract_from_mysql.py.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")
dbutils.widgets.text("batch", "next")  # next | all | 2025-06-02

from hospital.config import Config
from hospital.ingest import land_batch

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

landed = land_batch("../data/raw/extracts", f"{cfg.landing}/extracts", dbutils.widgets.get("batch"))
print("Landed:", landed or "nothing new - every extract has already been delivered")
