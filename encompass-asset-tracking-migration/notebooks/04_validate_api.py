# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - API check: response vs contract vs database
# MAGIC Checks status code, record count, required fields and values of the asset-status API (api/openapi.yaml, viewable in Swagger).

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "encompass")
dbutils.widgets.dropdown("response_file", "assets_status.json", ["assets_status.json", "assets_status_defect.json"])

import json

from pyspark.sql import functions as F

from encompass.api_checks import check_response
from encompass.config import Config
from encompass.delta_ops import ReconciliationError, write_table

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

# MAGIC %md
# MAGIC The response is a saved file, because Free Edition blocks most outbound internet calls.
# MAGIC With a live service, replace the next cell by `requests.get(url, headers=...)`.
# MAGIC Choose `assets_status_defect.json` above to see how a wrong API response is reported.

# COMMAND ----------

with open(os.path.abspath(f"../data/api_responses/{dbutils.widgets.get('response_file')}"), encoding="utf-8") as f:
    response = json.load(f)

rows = spark.table(cfg.table("lakehouse", "gold_asset_status")).withColumn("last_seen_at", F.date_format("last_seen_at", "yyyy-MM-dd HH:mm:ss")).collect()
results = check_response(response, {r["asset_id"]: r.asDict() for r in rows})
failures = [r for r in results if not r[-1]]

report = spark.createDataFrame(
    [(c, a, e, x, "PASS" if ok else "FAIL") for c, a, e, x, ok in results],
    "check_name string, asset_id string, expected string, actual string, status string",
).withColumn("checked_at", F.current_timestamp())
write_table(report, cfg.table("validation", "api_results"), mode="append")

print(f"{len(results)} checks, {len(failures)} failed")
for name, asset, expected, actual, _ in failures:
    print(f"  FAIL {name} {asset or ''}: expected {expected}, got {actual}")

# COMMAND ----------

if failures:
    raise ReconciliationError(f"API response does not match: {len(failures)} check(s) failed")
