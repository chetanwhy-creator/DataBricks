# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Gold: star schema
# MAGIC One claims fact table and six dimensions: date, member, drug, pharmacy, prescriber, plan.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")

from pyspark.sql import functions as F

from pbm.config import Config
from pbm.delta_ops import get_watermark, merge_upsert, newer_than, set_watermark

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
CONTROL = cfg.table("silver", "pipeline_watermarks")
FACT = cfg.table("gold", "fact_claims")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Dimensions
# MAGIC The surrogate key is a hash of the business key, so it stays the same on every reload.
# MAGIC Every dimension has a `-1` "Unknown" row for facts whose code is not in the reference data.

# COMMAND ----------

def ref(name):
    return cfg.table("bronze", f"ref_{name}")


dimensions = {
    "dim_plan": f"""SELECT xxhash64(plan_id) AS plan_key, plan_id, plan_name, line_of_business, bin_number, pcn, group_id FROM {ref('plans')}
        UNION ALL SELECT CAST(-1 AS BIGINT), 'UNKNOWN', 'Unknown', 'Unknown', NULL, NULL, NULL""",
    "dim_member": f"""SELECT xxhash64(member_id) AS member_key, member_id, CAST(birth_date AS DATE) AS birth_date, gender, plan_id,
            CAST(coverage_start AS DATE) AS coverage_start, CAST(coverage_end AS DATE) AS coverage_end FROM {ref('members')}
        UNION ALL SELECT CAST(-1 AS BIGINT), 'UNKNOWN', CAST(NULL AS DATE), NULL, NULL, CAST(NULL AS DATE), CAST(NULL AS DATE)""",
    "dim_drug": f"""SELECT xxhash64(ndc) AS drug_key, ndc, drug_name, strength, therapeutic_class, brand_generic FROM {ref('drugs')}
        UNION ALL SELECT CAST(-1 AS BIGINT), 'UNKNOWN', 'Unknown', NULL, 'Unknown', NULL""",
    "dim_pharmacy": f"""SELECT xxhash64(npi) AS pharmacy_key, npi AS pharmacy_npi, pharmacy_name, pharmacy_type, city, state FROM {ref('pharmacies')}
        UNION ALL SELECT CAST(-1 AS BIGINT), 'UNKNOWN', 'Unknown', NULL, NULL, NULL""",
    "dim_prescriber": f"""SELECT xxhash64(npi) AS prescriber_key, npi AS prescriber_npi, prescriber_name, specialty FROM {ref('prescribers')}
        UNION ALL SELECT CAST(-1 AS BIGINT), 'UNKNOWN', 'Unknown', NULL""",
    "dim_date": """SELECT CAST(date_format(d, 'yyyyMMdd') AS INT) AS date_key, d AS calendar_date, year(d) AS year, month(d) AS month,
            date_format(d, 'yyyy-MM') AS year_month, date_format(d, 'EEEE') AS day_name
        FROM (SELECT explode(sequence(DATE'2024-01-01', DATE'2026-12-31', INTERVAL 1 DAY)) AS d)""",
}
for name, query in dimensions.items():
    spark.sql(query).write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(cfg.table("gold", name))
    print(f"{name:16} {spark.table(cfg.table('gold', name)).count():>6} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Fact table
# MAGIC Only claims that changed since the last run are merged. A claim that was PAID yesterday and
# MAGIC reversed today is **updated** here, not added a second time.

# COMMAND ----------

watermark = get_watermark(spark, CONTROL, "gold_fact_claims")
changed = newer_than(spark.table(cfg.table("silver", "claims")), "updated_at", watermark)
high_mark = changed.agg(F.max("updated_at")).first()[0]

changed.createOrReplaceTempView("changed_claims")
fact = spark.sql(f"""
    SELECT c.authorization_number,
           CAST(date_format(c.date_of_service, 'yyyyMMdd') AS INT) AS date_key,
           COALESCE(m.member_key, -1)     AS member_key,
           COALESCE(d.drug_key, -1)       AS drug_key,
           COALESCE(p.pharmacy_key, -1)   AS pharmacy_key,
           COALESCE(r.prescriber_key, -1) AS prescriber_key,
           COALESCE(l.plan_key, -1)       AS plan_key,
           c.prescription_ref_number, c.fill_number, c.claim_status, c.reject_code,
           c.quantity_dispensed, c.days_supply, c.ingredient_cost_paid, c.dispensing_fee_paid,
           c.patient_pay_amount, c.total_amount_paid, c.net_paid_amount, c.reversal_auth,
           c.submitted_at, c.updated_at
    FROM changed_claims c
    LEFT JOIN {cfg.table('gold', 'dim_member')} m     ON m.member_id = c.cardholder_id
    LEFT JOIN {cfg.table('gold', 'dim_drug')} d       ON d.ndc = c.product_service_id
    LEFT JOIN {cfg.table('gold', 'dim_pharmacy')} p   ON p.pharmacy_npi = c.service_provider_id
    LEFT JOIN {cfg.table('gold', 'dim_prescriber')} r ON r.prescriber_npi = c.prescriber_id
    LEFT JOIN {cfg.table('gold', 'dim_plan')} l       ON l.bin_number = c.bin_number AND l.pcn = c.pcn AND l.group_id = c.group_id
""")
if high_mark is not None:
    merge_upsert(spark, fact, FACT, ["authorization_number"])
    set_watermark(spark, CONTROL, "gold_fact_claims", high_mark)

print("fact_claims rows:", spark.table(FACT).count())
