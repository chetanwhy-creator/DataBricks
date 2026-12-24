# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Land device events
# MAGIC Copies the daily event files into the landing volume, as the BLE / Wi-Fi gateways would.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "encompass")
dbutils.widgets.text("batch", "all")  # all | next | 2025-03-04

from encompass.config import Config
from encompass.ingest import land_batch

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

# The legacy results cover all three days, so land all of them before comparing.
landed = land_batch("../data/raw/events", f"{cfg.landing}/events", dbutils.widgets.get("batch"))
print("Landed:", landed or "nothing new")
