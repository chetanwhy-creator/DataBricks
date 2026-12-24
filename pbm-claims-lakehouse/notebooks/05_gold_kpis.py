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
}
for name, query in kpis.items():
    spark.sql(query).write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(g(name))

# COMMAND ----------

display(spark.table(g("kpi_reject_rate_by_plan")).orderBy("plan_name"))

# COMMAND ----------

display(spark.table(g("kpi_reject_codes")).orderBy("rejected_claims", ascending=False))

# COMMAND ----------

display(spark.table(g("kpi_drug_spend_by_class")).orderBy("net_plan_paid", ascending=False))
