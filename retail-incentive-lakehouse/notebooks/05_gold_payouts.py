# Databricks notebook source
# MAGIC %md
# MAGIC # 05 - Gold: incentive and commission payouts
# MAGIC Calculates slab incentives, tiered commissions and clawbacks, and writes them to an auditable payout ledger.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")

from pyspark.sql import functions as F

from retail.config import Config
from retail.delta_ops import merge_upsert
from retail.incentives import LEDGER_KEY, entitlements, payout_lines

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
LEDGER = cfg.table("gold", "payout_ledger")

sales = spark.table(cfg.table("silver", "sales"))
targets = spark.table(cfg.table("silver", "targets"))
retailers = spark.table(cfg.table("silver", "retailers_scd2"))
schemes = spark.table(cfg.table("silver", "schemes_scd2"))

# COMMAND ----------

# MAGIC %md
# MAGIC Every month that has sales but no payout yet is calculated, oldest first. The latest month is always
# MAGIC recalculated, so running the job twice gives the same ledger (MERGE replaces the same lines).

# COMMAND ----------

periods = [r[0] for r in sales.select("posting_period").distinct().orderBy("posting_period").collect()]
done = set()
if spark.catalog.tableExists(LEDGER):
    done = {r[0] for r in spark.table(LEDGER).select("payout_period").distinct().collect()}
to_run = [p for p in periods if p not in done or p == periods[-1]]
print("Payout periods to calculate:", to_run)

for period in to_run:
    entitled = entitlements(sales, targets, retailers, schemes, as_of_period=period)
    if spark.catalog.tableExists(LEDGER):
        paid_before = spark.table(LEDGER).where(F.col("payout_period") < period).select("sales_period", "payee_type", "payee_id", "scheme_id", "payout_amount")
    else:
        paid_before = entitled.select("sales_period", "payee_type", "payee_id", "scheme_id", F.col("entitled_amount").alias("payout_amount")).limit(0)
    lines = payout_lines(entitled, paid_before, period).withColumn("calculated_at", F.current_timestamp())
    merge_upsert(spark, lines, LEDGER, LEDGER_KEY)

# COMMAND ----------

display(spark.sql(f"""
    SELECT payout_period, line_type, COUNT(*) AS lines, SUM(payout_amount) AS amount
    FROM {LEDGER} GROUP BY payout_period, line_type ORDER BY payout_period, line_type
"""))

# COMMAND ----------

# MAGIC %md
# MAGIC Audit trail of the biggest clawbacks: what was sold, what is due now, what had been paid.

# COMMAND ----------

display(spark.sql(f"""
    SELECT payout_period, sales_period, payee_id, scheme_id, net_sales, achievement_pct, rate_pct, entitled_amount, previously_paid, payout_amount
    FROM {LEDGER} WHERE line_type = 'CLAWBACK' ORDER BY payout_amount LIMIT 10
"""))
