# Databricks notebook source
# MAGIC %md
# MAGIC # 00 - Setup (run once)
# MAGIC Creates the Unity Catalog schemas and volumes.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")

from hospital.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

if cfg.catalog not in [row[0] for row in spark.sql("SHOW CATALOGS").collect()]:
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {cfg.catalog}")

for layer in ("bronze", "silver", "gold", "qa"):
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {cfg.schema(layer)}")

spark.sql(f"CREATE VOLUME IF NOT EXISTS {cfg.schema('bronze')}.landing")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {cfg.schema('bronze')}.checkpoints")
print("Setup complete. Landing volume:", cfg.landing)
