# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Land source files (stands in for Azure Data Factory)
# MAGIC In Azure, the ADF pipeline in the adf folder copies files from SFTP, HTTPS and Blob Storage into ADLS Gen2. Without an Azure subscription, this notebook puts the same files into the same folder layout.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")
dbutils.widgets.text("batch", "next")  # next | all | 2025-02
dbutils.widgets.text("landing_mode", "simulate")  # simulate | adf (files were already delivered by ADF)

from retail.config import Config
from retail.ingest import land_batch

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

if dbutils.widgets.get("landing_mode") == "adf":
    print("Files are delivered by Azure Data Factory - nothing to simulate")
else:
    landed = land_batch("../data/raw", cfg.landing, dbutils.widgets.get("batch"))
    print("Landed:", landed or "nothing new - every month has already been delivered")
