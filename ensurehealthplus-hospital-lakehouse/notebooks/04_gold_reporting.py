# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Gold: hospital reporting
# MAGIC Dimensions without personal data, fact tables, and KPIs for revenue, doctors, laboratory and unpaid bills.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")

from pyspark.sql import functions as F

from hospital.config import Config
from hospital.delta_ops import write_table
from hospital.transforms import deidentify_patients, patient_hash

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
s, g = (lambda n: cfg.table("silver", n)), (lambda n: cfg.table("gold", n))

# "Today" is the newest extract, so results do not change with the real calendar date.
as_of = spark.sql(f"SELECT CAST(MAX(updated_at) AS DATE) FROM {s('appointments')}").first()[0]
print("Reporting date:", as_of)

# COMMAND ----------

write_table(deidentify_patients(spark.table(s("patients")), str(as_of)), g("dim_patient"))
write_table(spark.table(s("appointments")).withColumn("patient_key", patient_hash("patient_id")).drop("patient_id", "_source_file", "processed_at"), g("fact_appointments"))

tables = {
    "dim_doctor": f"SELECT d.doctor_id, d.doctor_name, d.daily_slots, d.department_id, p.department_name FROM {s('doctors')} d JOIN {s('departments')} p USING (department_id)",
    "fact_billing": f"""
        SELECT i.invoice_id, i.appointment_id, i.invoice_date, d.department_id, d.department_name, i.consultation_amount, i.lab_amount, i.pharmacy_amount, i.discount_amount,
               i.total_amount, COALESCE(p.paid_amount, 0) AS paid_amount, i.total_amount - COALESCE(p.paid_amount, 0) AS outstanding_amount, i.status AS invoice_status
        FROM {s('invoices')} i
        JOIN {s('appointments')} a ON a.appointment_id = i.appointment_id
        JOIN {g('dim_doctor')} d ON d.doctor_id = a.doctor_id
        LEFT JOIN (SELECT invoice_id, SUM(amount) AS paid_amount FROM {s('payments')} WHERE status = 'SUCCESS' GROUP BY invoice_id) p ON p.invoice_id = i.invoice_id""",
    "fact_lab": f"""
        SELECT l.lab_order_id, l.appointment_id, l.test_name, l.ordered_at, l.reported_at, l.result_flag,
               ROUND((unix_timestamp(l.reported_at) - unix_timestamp(l.ordered_at)) / 3600, 2) AS turnaround_hours
        FROM {s('lab_orders')} l""",
    "kpi_department_revenue": f"""
        SELECT department_name, date_format(invoice_date, 'yyyy-MM') AS year_month, COUNT(*) AS invoices, SUM(total_amount) AS billed_amount, SUM(paid_amount) AS collected_amount,
               SUM(outstanding_amount) AS outstanding_amount, ROUND(100 * SUM(paid_amount) / SUM(total_amount), 2) AS collection_rate_pct
        FROM {g('fact_billing')} GROUP BY department_name, date_format(invoice_date, 'yyyy-MM')""",
    "kpi_doctor_utilization": f"""
        SELECT d.doctor_name, d.department_name, a.doctor_id, COUNT(*) AS total_appointments, COUNT_IF(a.status = 'COMPLETED') AS completed, COUNT_IF(a.status = 'NO_SHOW') AS no_shows,
               ROUND(100.0 * COUNT_IF(a.status = 'NO_SHOW') / NULLIF(COUNT_IF(a.status IN ('COMPLETED', 'NO_SHOW')), 0), 2) AS no_show_rate_pct,
               ROUND(100.0 * COUNT_IF(a.status <> 'CANCELLED') / (MAX(d.daily_slots) * COUNT(DISTINCT CAST(a.scheduled_at AS DATE))), 2) AS slot_utilization_pct
        FROM {g('fact_appointments')} a JOIN {g('dim_doctor')} d ON d.doctor_id = a.doctor_id
        GROUP BY d.doctor_name, d.department_name, a.doctor_id""",
    "kpi_lab_turnaround": f"""
        SELECT test_name, COUNT(*) AS orders, COUNT_IF(reported_at IS NULL) AS pending, ROUND(AVG(turnaround_hours), 2) AS avg_hours, MAX(turnaround_hours) AS max_hours,
               ROUND(100.0 * COUNT_IF(turnaround_hours <= 24) / NULLIF(COUNT(turnaround_hours), 0), 2) AS within_24h_pct
        FROM {g('fact_lab')} GROUP BY test_name""",
    "kpi_outstanding_aging": f"""
        SELECT CASE WHEN days <= 7 THEN '1) 0-7 days' WHEN days <= 15 THEN '2) 8-15 days' WHEN days <= 30 THEN '3) 16-30 days' ELSE '4) over 30 days' END AS age_bucket,
               COUNT(*) AS invoices, SUM(outstanding_amount) AS outstanding_amount
        FROM (SELECT outstanding_amount, date_diff(DATE'{as_of}', invoice_date) AS days FROM {g('fact_billing')} WHERE outstanding_amount > 0) GROUP BY 1""",
}
for name, query in tables.items():
    write_table(spark.sql(query), g(name))
    print(f"built {name:26} {spark.table(g(name)).count():>6} rows")

# Column list of every Gold table; the QA suite uses it to prove that no personal data is published.
inventory = [(t, c) for t in ["dim_patient", "fact_appointments", *tables] for c in spark.table(g(t)).columns]
write_table(spark.createDataFrame(inventory, "table_name string, column_name string"), g("column_inventory"))

# COMMAND ----------

display(spark.table(g("kpi_department_revenue")).orderBy("year_month", "department_name"))

# COMMAND ----------

display(spark.table(g("kpi_lab_turnaround")).orderBy("test_name"))

# COMMAND ----------

display(spark.table(g("kpi_outstanding_aging")).orderBy("age_bucket"))
