# Databricks notebook source
# MAGIC %md
# MAGIC # 00 - Setup (run once)
# MAGIC Creates the Unity Catalog schemas and volumes, and copies the reference files into the landing volume.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")

from pbm.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Unity Catalog structure
# MAGIC `catalog` > `schema` (one per layer) > tables. Raw files live in **volumes**.
# MAGIC The default catalog `workspace` already exists in every Free Edition account.

# COMMAND ----------

if cfg.catalog not in ("workspace", "main"):
    spark.sql(f"CREATE CATALOG IF NOT EXISTS {cfg.catalog}")

for layer in ("bronze", "silver", "gold"):
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {cfg.schema(layer)}")

spark.sql(f"CREATE VOLUME IF NOT EXISTS {cfg.schema('bronze')}.landing")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {cfg.schema('bronze')}.checkpoints")

# COMMAND ----------

import shutil

source = os.path.abspath("../data/raw/reference")
target = f"{cfg.landing}/reference"
os.makedirs(target, exist_ok=True)
for name in sorted(os.listdir(source)):
    shutil.copyfile(f"{source}/{name}", f"{target}/{name}")
    print("copied", name)

print("\nSetup complete. Landing volume:", cfg.landing)
