# Databricks notebook source
# MAGIC %md
# MAGIC # 90 - Protect patient data with a dynamic view
# MAGIC Not part of the job. Shows a masked view: only members of a group see names and phone numbers.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")
dbutils.widgets.text("privileged_group", "hospital_clinical_staff")

from hospital.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
group = dbutils.widgets.get("privileged_group")

# COMMAND ----------

spark.sql(f"""
    CREATE OR REPLACE VIEW {cfg.table('gold', 'v_patients_masked')} AS
    SELECT patient_id,
           CASE WHEN is_account_group_member('{group}') THEN concat(first_name, ' ', last_name) ELSE '***' END AS patient_name,
           CASE WHEN is_account_group_member('{group}') THEN phone ELSE concat('XXXXXX', right(phone, 4)) END AS phone,
           gender, city
    FROM {cfg.table('silver', 'patients')}
""")
display(spark.table(cfg.table("gold", "v_patients_masked")).limit(5))

# COMMAND ----------

# MAGIC %md
# MAGIC Analysts then get access to the view and not to the Silver table:
# MAGIC ```sql
# MAGIC GRANT USE SCHEMA ON SCHEMA workspace.hospital_gold TO `analysts`;
# MAGIC GRANT SELECT ON VIEW workspace.hospital_gold.v_patients_masked TO `analysts`;
# MAGIC ```
