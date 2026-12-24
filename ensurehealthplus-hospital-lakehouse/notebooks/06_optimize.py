# Databricks notebook source
# MAGIC %md
# MAGIC # 06 - Optimize
# MAGIC Compacts files and sorts by the most used filter columns.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")

from hospital.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

spark.sql(f"OPTIMIZE {cfg.table('silver', 'appointments')} ZORDER BY (patient_id, scheduled_at)")
display(spark.sql(f"OPTIMIZE {cfg.table('gold', 'fact_billing')} ZORDER BY (invoice_date, department_id)"))
