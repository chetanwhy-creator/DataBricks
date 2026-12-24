# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Land claim files
# MAGIC Plays the role of the PBM switch dropping its daily file. Each run copies the next day from the repo into the landing volume.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")
dbutils.widgets.text("batch", "next")  # next | all | 2025-01-03

from pbm.config import Config
from pbm.ingest import land_batch

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

landed = land_batch("../data/raw/claims", f"{cfg.landing}/claims", dbutils.widgets.get("batch"))
print("Landed:", landed or "nothing new - every file has already been delivered")
