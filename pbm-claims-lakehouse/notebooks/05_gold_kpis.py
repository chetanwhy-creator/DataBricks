# Databricks notebook source
# MAGIC %md
# MAGIC # 05 - Gold: KPI tables
# MAGIC Reject rate by plan, reject-code analysis, drug spend by therapeutic class, and a daily summary.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")

from pbm.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
g = lambda name: cfg.table("gold", name)

# COMMAND ----------

kpis = {
    "kpi_reject_rate_by_plan": f"""
        SELECT p.plan_name, p.line_of_business, d.year_month,
               COUNT(*) AS total_claims,
               COUNT_IF(f.claim_status = 'REJECTED') AS rejected_claims,
               ROUND(100.0 * COUNT_IF(f.claim_status = 'REJECTED') / COUNT(*), 2) AS reject_rate_pct
        FROM {g('fact_claims')} f JOIN {g('dim_plan')} p USING (plan_key) JOIN {g('dim_date')} d USING (date_key)
        GROUP BY p.plan_name, p.line_of_business, d.year_month""",
    "kpi_reject_codes": f"""
        SELECT f.reject_code, r.reject_description, COUNT(*) AS rejected_claims,
               ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_rejects
        FROM {g('fact_claims')} f LEFT JOIN {cfg.table('bronze', 'ref_reject_codes')} r ON r.reject_code = f.reject_code
        WHERE f.claim_status = 'REJECTED'
        GROUP BY f.reject_code, r.reject_description""",
    "kpi_drug_spend_by_class": f"""
        SELECT d.therapeutic_class, COUNT_IF(f.claim_status = 'PAID') AS paid_claims,
               SUM(f.net_paid_amount) AS net_plan_paid,
               SUM(CASE WHEN d.brand_generic = 'G' AND f.claim_status = 'PAID' THEN 1 ELSE 0 END) AS generic_claims,
               ROUND(SUM(f.net_paid_amount) / NULLIF(COUNT_IF(f.claim_status = 'PAID'), 0), 2) AS avg_cost_per_claim
        FROM {g('fact_claims')} f JOIN {g('dim_drug')} d USING (drug_key)
        GROUP BY d.therapeutic_class""",
    "kpi_daily_summary": f"""
        SELECT d.calendar_date, COUNT(*) AS total_claims,
               COUNT_IF(f.claim_status = 'PAID') AS paid_claims, COUNT_IF(f.claim_status = 'REJECTED') AS rejected_claims,
               COUNT_IF(f.claim_status = 'REVERSED') AS reversed_claims, SUM(f.net_paid_amount) AS net_plan_paid
        FROM {g('fact_claims')} f JOIN {g('dim_date')} d USING (date_key)
        GROUP BY d.calendar_date""",
    # CR-001: what happened to claims that were rejected because a prior authorization was missing?
    "kpi_prior_auth_followup": f"""
        WITH rejected AS (
            SELECT f.authorization_number, f.member_key, f.drug_key, f.plan_key, f.submitted_at, m.member_id, d.ndc, d.drug_name
            FROM {g('fact_claims')} f JOIN {g('dim_member')} m USING (member_key) JOIN {g('dim_drug')} d USING (drug_key)
            WHERE f.claim_status = 'REJECTED' AND f.reject_code = '75'),
        latest_pa AS (
            SELECT * FROM (SELECT p.*, ROW_NUMBER() OVER (PARTITION BY member_id, ndc ORDER BY requested_at DESC, pa_number DESC) AS rn
                           FROM {cfg.table('silver', 'prior_authorizations')} p) WHERE rn = 1),
        paid AS (SELECT member_key, drug_key, MAX(submitted_at) AS last_paid_at FROM {g('fact_claims')} WHERE claim_status = 'PAID' GROUP BY member_key, drug_key)
        SELECT l.plan_name, r.drug_name, COALESCE(a.status, 'NOT_REQUESTED') AS pa_status, COUNT(*) AS rejected_claims,
               COUNT_IF(p.last_paid_at > r.submitted_at) AS paid_later,
               COUNT_IF(a.status = 'APPROVED' AND (p.last_paid_at IS NULL OR p.last_paid_at <= r.submitted_at)) AS approved_not_refilled
        FROM rejected r JOIN {g('dim_plan')} l USING (plan_key)
        LEFT JOIN latest_pa a ON a.member_id = r.member_id AND a.ndc = r.ndc
        LEFT JOIN paid p ON p.member_key = r.member_key AND p.drug_key = r.drug_key
        GROUP BY l.plan_name, r.drug_name, COALESCE(a.status, 'NOT_REQUESTED')""",
}
for name, query in kpis.items():
    spark.sql(query).write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(g(name))

# COMMAND ----------

display(spark.table(g("kpi_reject_rate_by_plan")).orderBy("plan_name"))

# COMMAND ----------

display(spark.table(g("kpi_reject_codes")).orderBy("rejected_claims", ascending=False))

# COMMAND ----------

display(spark.table(g("kpi_drug_spend_by_class")).orderBy("net_plan_paid", ascending=False))

# COMMAND ----------

display(spark.table(g("kpi_prior_auth_followup")).groupBy("pa_status").sum("rejected_claims", "paid_later", "approved_not_refilled").orderBy("pa_status"))
