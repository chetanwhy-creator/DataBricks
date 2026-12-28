# Databricks notebook source
# MAGIC %md
# MAGIC # 91 - Change a setting (with a record)
# MAGIC Changes a business rule without changing code. Every change is stored with ticket, reason, old value and new value.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")
dbutils.widgets.text("setting_name", "max_days_supply")
dbutils.widgets.text("new_value", "")
dbutils.widgets.text("ticket", "")
dbutils.widgets.text("reason", "")

from pbm.config import Config
from pbm.settings import change_setting

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
SETTINGS, LOG = cfg.table("ops", "app_settings"), cfg.table("ops", "config_change_log")
name, new_value = dbutils.widgets.get("setting_name"), dbutils.widgets.get("new_value")

# COMMAND ----------

if new_value:
    user = spark.sql("SELECT current_user()").first()[0]
    old = change_setting(spark, SETTINGS, LOG, name, new_value, dbutils.widgets.get("ticket"), dbutils.widgets.get("reason"), user)
    print(f"{name}: {old} -> {new_value}. Used from the next job run on. To undo it, set {old} again.")
else:
    print("Nothing changed. Fill in new_value, ticket and reason to change a setting.")

# COMMAND ----------

display(spark.table(SETTINGS).orderBy("setting_name"))

# COMMAND ----------

if spark.catalog.tableExists(LOG):
    display(spark.table(LOG).orderBy("changed_at", ascending=False))
