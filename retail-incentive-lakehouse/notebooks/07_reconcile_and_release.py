# Databricks notebook source
# MAGIC %md
# MAGIC # 07 - Reconciliation before payout release
# MAGIC Ties source sales totals to the payouts. If anything differs the job fails and the payouts are not released.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")

from pyspark.sql import functions as F

from retail.config import Config
from retail.delta_ops import ReconciliationError, record_checks, write_table
from retail.incentives import entitlements

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
b, s, g = (lambda n: cfg.table("bronze", n)), (lambda n: cfg.table("silver", n)), (lambda n: cfg.table("gold", n))


def value(query):
    return spark.sql(query).first()[0]


# COMMAND ----------

# Source total straight from the raw text, without using any Silver logic except the quarantine list
raw_total = f"""
    SELECT SUM(CASE WHEN txn_type = 'SALE' THEN amount ELSE -amount END) FROM (
        SELECT DISTINCT txn_id, txn_type, CAST(net_amount AS DECIMAL(18,2)) AS amount FROM {b('sales_transactions')} r
        WHERE NOT EXISTS (SELECT 1 FROM {s('sales_quarantine')} q WHERE q.txn_id = r.txn_id))"""

last_period = value(f"SELECT MAX(posting_period) FROM {s('sales')}")
recalculated = entitlements(
    spark.table(s("sales")), spark.table(s("targets")), spark.table(s("retailers_scd2")), spark.table(s("schemes_scd2")), last_period
).agg(F.sum("entitled_amount")).first()[0]

checks = [
    ("completeness: raw = sales + quarantined + duplicates",
     value(f"SELECT COUNT(*) FROM {b('sales_transactions')}"),
     sum(value(f"SELECT COUNT(*) FROM {s(t)}") for t in ("sales", "sales_quarantine", "sales_duplicates"))),
    ("net sales: raw files = Silver", value(raw_total), value(f"SELECT SUM(signed_amount) FROM {s('sales')}")),
    ("net sales: Silver = Gold", value(f"SELECT SUM(signed_amount) FROM {s('sales')}"), value(f"SELECT SUM(net_sales) FROM {g('fact_monthly_sales')}")),
    # Each month's distributor lines must cover all sales of that month: nobody's sales were left out of a payout
    ("payout base: sales behind commissions = net sales at payout time",
     value(f"SELECT SUM(signed_amount) FROM {s('sales')} WHERE posting_period = sales_period"),
     value(f"SELECT SUM(net_sales) FROM {g('payout_ledger')} WHERE line_type = 'COMMISSION'")),
    ("payout base: sales behind incentives = net sales at payout time",
     value(f"SELECT SUM(signed_amount) FROM {s('sales')} WHERE posting_period = sales_period"),
     value(f"SELECT SUM(net_sales) FROM {g('payout_ledger')} WHERE line_type = 'INCENTIVE'")),
    ("ledger: total paid to date = entitlement recalculated from scratch", recalculated, value(f"SELECT SUM(payout_amount) FROM {g('payout_ledger')}")),
    ("ledger: no duplicate lines", 0,
     value(f"SELECT COUNT(*) FROM (SELECT 1 FROM {g('payout_ledger')} GROUP BY payout_period, sales_period, payee_type, payee_id, scheme_id HAVING COUNT(*) > 1)")),
    ("SCD2: every retailer has at most one current row", 0,
     value(f"SELECT COUNT(*) FROM (SELECT 1 FROM {s('retailers_scd2')} WHERE is_current GROUP BY retailer_id HAVING COUNT(*) > 1)")),
    ("KPI: net payout = ledger", value(f"SELECT SUM(payout_amount) FROM {g('payout_ledger')}"), value(f"SELECT SUM(net_payout) FROM {g('kpi_payout_cost')}")),
]
failures = record_checks(spark, checks, g("reconciliation_log"))
if failures:
    raise ReconciliationError(f"Payouts NOT released. {len(failures)} check(s) failed: " + "; ".join(f[0] for f in failures))

# COMMAND ----------

# MAGIC %md
# MAGIC All checks passed: publish the released payouts. Finance and Power BI read this table, never the ledger directly.

# COMMAND ----------

write_table(spark.table(g("payout_ledger")).withColumn("released_at", F.current_timestamp()), g("payouts_released"))
print(f"All {len(checks)} checks passed. Payouts up to {last_period} released.")
