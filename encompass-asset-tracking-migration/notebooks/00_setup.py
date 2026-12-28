# Databricks notebook source
# MAGIC %md
# MAGIC # 00 - Setup (run once)
# MAGIC Creates schemas and volumes, and copies the master data.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "encompass")

import shutil

from encompass.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

if cfg.catalog not in [row[0] for row in spark.sql("SHOW CATALOGS").collect()]:
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {cfg.catalog}")

# bronze = landing volume | lakehouse = pipeline tables | legacy = old results | validation = comparison results
for layer in ("bronze", "lakehouse", "legacy", "validation"):
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {cfg.schema(layer)}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {cfg.schema('bronze')}.landing")

# COMMAND ----------

target = f"{cfg.landing}/master"
os.makedirs(target, exist_ok=True)
for name in sorted(os.listdir("../data/raw/master")):
    shutil.copyfile(f"../data/raw/master/{name}", f"{target}/{name}")
print("Setup complete. Landing volume:", cfg.landing)
