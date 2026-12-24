# Databricks notebook source
# MAGIC %md
# MAGIC # 07 - Optimize Gold tables
# MAGIC Compacts small files and sorts the data so that filters on common columns read fewer files.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")

from pbm.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

# Z-order columns are the ones the dashboard filters and joins on.
display(spark.sql(f"OPTIMIZE {cfg.table('gold', 'fact_claims')} ZORDER BY (date_key, plan_key, drug_key)"))

# COMMAND ----------

spark.sql(f"OPTIMIZE {cfg.table('silver', 'claims')} ZORDER BY (authorization_number)")
spark.sql(f"ANALYZE TABLE {cfg.table('gold', 'fact_claims')} COMPUTE STATISTICS FOR ALL COLUMNS")
