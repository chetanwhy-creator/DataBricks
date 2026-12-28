# Databricks notebook source
# MAGIC %md
# MAGIC # 08 - Monitoring: is the application healthy?
# MAGIC Runs as its own job one hour after the load. It is separate on purpose: a monitor inside the load job cannot notice that the job never started.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")
dbutils.widgets.text("alert_url", "")  # optional: webhook of Teams, ServiceNow or Power Automate

from pyspark.sql import functions as F

from pbm.config import Config
from pbm.delta_ops import get_watermark, newer_than, write_table
from pbm.monitoring import evaluate, pct
from pbm.settings import get_number

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
b, s, g, o = (lambda n: cfg.table("bronze", n)), (lambda n: cfg.table("silver", n)), (lambda n: cfg.table("gold", n)), (lambda n: cfg.table("ops", n))


def value(query):
    return spark.sql(query).first()[0]


# COMMAND ----------

names = ["monitor_max_hours_since_load", "monitor_min_volume_pct", "monitor_max_quarantine_pct", "monitor_max_duplicate_pct", "monitor_max_unmatched_days"]
limits = {n: get_number(spark, o("app_settings"), n) for n in names}

raw_rows = value(f"SELECT COUNT(*) FROM {b('claims_raw')}")
files = [r[0] for r in spark.sql(f"SELECT COUNT(*) FROM {b('claims_raw')} GROUP BY _source_file ORDER BY MAX(_ingested_at), _source_file").collect()]
waiting = newer_than(spark.table(b("claims_raw")), "_ingested_at", get_watermark(spark, s("pipeline_watermarks"), "silver_claims")).count()

metrics = {
    "hours_since_load": round(value(f"SELECT (unix_timestamp(current_timestamp()) - unix_timestamp(MAX(_ingested_at))) / 3600.0 FROM {b('claims_raw')}"), 2),
    "rows_waiting": waiting,
    "failed_checks": value(f"SELECT COUNT_IF(status = 'FAIL') FROM {g('reconciliation_log')} WHERE checked_at = (SELECT MAX(checked_at) FROM {g('reconciliation_log')})"),
    "quarantine_pct": pct(value(f"SELECT COUNT(*) FROM {s('claims_quarantine')}"), raw_rows),
    "duplicate_pct": pct(value(f"SELECT COUNT(*) FROM {s('claim_duplicates')}"), raw_rows),
    # Age is measured against the newest claim, because the sample data is from January 2025
    "old_unmatched": value(f"""SELECT COUNT(*) FROM {s('unmatched_reversals')} WHERE date_diff((SELECT MAX(date_of_service) FROM {s('claims')}),
                               CAST(submitted_at AS DATE)) > {int(limits['monitor_max_unmatched_days'])}"""),
    "volume_pct": pct(files[-1], sum(files[:-1]) / len(files[:-1])) if len(files) > 1 else None,
}
results = evaluate(metrics, limits)

# COMMAND ----------

report = spark.createDataFrame(results, "check_name string, value double, limit_value double, status string, action string").withColumn("checked_at", F.current_timestamp())
write_table(report, o("health_log"), mode="append")
for name, actual, limit, status, action in results:
    print(f"{status:9}{name:32} value={actual:<10} limit={limit:<8} {action}")

# COMMAND ----------

problems = [r for r in results if r[3] != "OK"]
critical = [r for r in problems if r[3] == "CRITICAL"]
alert_url = dbutils.widgets.get("alert_url")
if problems and alert_url:
    import requests

    text = "; ".join(f"{r[3]} {r[0]}={r[1]} (limit {r[2]}). {r[4]}" for r in problems)
    requests.post(alert_url, json={"application": "pbm-claims-lakehouse", "text": text}, timeout=30).raise_for_status()

if critical:
    raise Exception("Application is not healthy: " + ", ".join(r[0] for r in critical))
print(f"\nNo critical problem. Warnings: {len(problems)}")
