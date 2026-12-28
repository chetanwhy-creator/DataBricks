# Databricks notebook source
# MAGIC %md
# MAGIC # 06 - Reconciliation (fails the job on any mismatch)
# MAGIC Recalculates totals straight from the raw Bronze text and compares them with Gold. Any difference raises an error, so wrong numbers are never published quietly.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")

from pbm.config import Config
from pbm.delta_ops import ReconciliationError, record_checks

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
b, s, g = (lambda n: cfg.table("bronze", n)), (lambda n: cfg.table("silver", n)), (lambda n: cfg.table("gold", n))


def value(query):
    return spark.sql(query).first()[0]


# COMMAND ----------

fact, raw = g("fact_claims"), b("claims_raw")
valid_raw = f"""(SELECT DISTINCT authorization_number, transaction_code, transaction_status, total_amount_paid
                 FROM {raw} r LEFT ANTI JOIN {s('claims_quarantine')} q ON r._row_id = q._row_id)"""

checks = [
    # Completeness: every raw row is accounted for somewhere
    ("completeness: raw = loaded + quarantined + duplicates",
     value(f"SELECT COUNT(*) FROM {raw}"),
     value(f"SELECT COUNT(*) FROM {s('claim_transactions')}") + value(f"SELECT COUNT(*) FROM {s('claims_quarantine')}")
     + value(f"SELECT COUNT(*) FROM {s('claim_duplicates')}")),
    ("completeness: raw B1 claims = fact rows",
     value(f"SELECT COUNT(*) FROM {valid_raw} WHERE transaction_code = 'B1'"), value(f"SELECT COUNT(*) FROM {fact}")),
    # Uniqueness
    ("uniqueness: no authorization number appears twice",
     0, value(f"SELECT COUNT(*) - COUNT(DISTINCT authorization_number) FROM {fact}")),
    # Paid amount tie-out
    ("paid amount: raw B1 paid = fact gross paid",
     value(f"SELECT SUM(CAST(total_amount_paid AS DECIMAL(12,2))) FROM {valid_raw} WHERE transaction_code = 'B1' AND transaction_status = 'P'"),
     value(f"SELECT SUM(total_amount_paid) FROM {fact} WHERE claim_status IN ('PAID','REVERSED')")),
    ("paid amount: gross - reversed = net",
     value(f"SELECT SUM(total_amount_paid) - SUM(CASE WHEN claim_status = 'REVERSED' THEN total_amount_paid ELSE 0 END) FROM {fact}"),
     value(f"SELECT SUM(net_paid_amount) FROM {fact}")),
    ("reversals: raw B2 = reversed claims + still unmatched",
     value(f"SELECT COUNT(*) FROM {valid_raw} WHERE transaction_code = 'B2'"),
     value(f"SELECT COUNT(*) FROM {fact} WHERE claim_status = 'REVERSED'") + value(f"SELECT COUNT(*) FROM {s('unmatched_reversals')}")),
    # Star schema and KPI tables
    ("integrity: facts without a known dimension row",
     0, value(f"SELECT COUNT(*) FROM {fact} WHERE -1 IN (member_key, drug_key, pharmacy_key, prescriber_key, plan_key)")),
    ("KPI: drug spend by class = fact net paid",
     value(f"SELECT SUM(net_paid_amount) FROM {fact}"), value(f"SELECT SUM(net_plan_paid) FROM {g('kpi_drug_spend_by_class')}")),
    ("KPI: claims by plan = fact rows",
     value(f"SELECT COUNT(*) FROM {fact}"), value(f"SELECT SUM(total_claims) FROM {g('kpi_reject_rate_by_plan')}")),
    ("KPI: prior-auth follow-up covers every code 75 reject",
     value(f"SELECT COUNT(*) FROM {fact} WHERE claim_status = 'REJECTED' AND reject_code = '75'"),
     value(f"SELECT COALESCE(SUM(rejected_claims), 0) FROM {g('kpi_prior_auth_followup')}")),
]
failures = record_checks(spark, checks, g("reconciliation_log"))

# COMMAND ----------

if failures:
    raise ReconciliationError(f"{len(failures)} reconciliation check(s) failed: " + "; ".join(f[0] for f in failures))
print(f"All {len(checks)} checks passed")
