# Databricks notebook source
# MAGIC %md
# MAGIC # 90 - Demo: break the data, watch the job fail, restore it
# MAGIC Not part of the job. Proves that reconciliation works, and shows Delta time travel.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")
dbutils.widgets.dropdown("action", "history", ["history", "break", "restore"])

from pbm.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
FACT = cfg.table("gold", "fact_claims")
action = dbutils.widgets.get("action")

# COMMAND ----------

# MAGIC %md
# MAGIC 1. Choose **break** above and run all. One claim gets an extra $100.
# MAGIC 2. Run `06_reconcile`. It fails, and names the checks that do not tie out.
# MAGIC 3. Choose **restore** and run all. Delta goes back to the version before the bad update.
# MAGIC 4. Run `06_reconcile` again. It passes.

# COMMAND ----------

if action == "break":
    victim = spark.sql(f"SELECT MIN(authorization_number) FROM {FACT} WHERE claim_status = 'PAID'").first()[0]
    spark.sql(f"UPDATE {FACT} SET total_amount_paid = total_amount_paid + 100 WHERE authorization_number = '{victim}'").collect()
    print("Added $100 to claim", victim)

if action == "restore":
    bad = spark.sql(f"DESCRIBE HISTORY {FACT}").where("operation = 'UPDATE'").agg({"version": "max"}).first()[0]
    spark.sql(f"RESTORE TABLE {FACT} TO VERSION AS OF {bad - 1}").collect()
    print("Restored to version", bad - 1)

# COMMAND ----------

display(spark.sql(f"DESCRIBE HISTORY {FACT}").select("version", "timestamp", "operation"))
