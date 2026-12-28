# Databricks notebook source
# MAGIC %md
# MAGIC # 02b - Prior authorizations from a REST API
# MAGIC Reads new and changed prior authorizations (PA) from another application's API and merges them into Silver. Change request CR-001.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")
dbutils.widgets.text("pa_api_url", "mock")  # mock = built-in test server | https://... = real system
dbutils.widgets.text("pa_secret_scope", "pbm")

import json

from pyspark.sql import functions as F

from pbm import mock_pa_api
from pbm.api_client import PriorAuthClient
from pbm.config import Config
from pbm.delta_ops import merge_upsert, write_table

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
RAW, SILVER = cfg.table("bronze", "prior_auth_raw"), cfg.table("silver", "prior_authorizations")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Call the API
# MAGIC The token of a real system belongs in a **secret scope**, never in code. The mock server answers some calls with
# MAGIC 429 or 503 on purpose, so you can see the retries.

# COMMAND ----------

url, server = dbutils.widgets.get("pa_api_url"), None
if url == "mock":
    # The mock system lives in January 2025: its "now" is the end of the newest claim day that has landed.
    newest_day = max(os.listdir(f"{cfg.landing}/claims"))
    server, url = mock_pa_api.start(os.path.abspath("../data/api/prior_authorizations.json"), moment=f"{newest_day} 23:59:59")
    token = mock_pa_api.TOKEN
else:
    token = dbutils.secrets.get(dbutils.widgets.get("pa_secret_scope"), "pa_api_token")

# Ask only for records that changed since the newest one we have. "At or after" can deliver the last record again.
# That is safe because of the MERGE. "After" could miss a record that was changed in the same second.
since = None
if spark.catalog.tableExists(SILVER):
    since = spark.sql(f"SELECT date_format(MAX(updated_at), 'yyyy-MM-dd HH:mm:ss') FROM {SILVER}").first()[0]

client = PriorAuthClient(url, token)
try:
    records = client.prior_authorizations(updated_since=since)
finally:
    if server:
        server.shutdown()
print(f"Changed since {since}: {len(records)} records, {client.calls} calls, {client.retries} retries")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Bronze: keep the answer as received. Silver: typed, one row per authorization.

# COMMAND ----------

if records:
    raw = spark.createDataFrame([(r["pa_number"], json.dumps(r)) for r in records], "pa_number string, payload string")
    write_table(raw.withColumn("_ingested_at", F.current_timestamp()), RAW, mode="append")

    columns = ["pa_number", "member_id", "ndc", "status", "requested_at", "decided_at", "valid_to", "updated_at"]
    typed = spark.createDataFrame([tuple(r[c] for c in columns) for r in records], ", ".join(f"{c} string" for c in columns))
    for name, kind in {"requested_at": "timestamp", "decided_at": "timestamp", "valid_to": "date", "updated_at": "timestamp"}.items():
        typed = typed.withColumn(name, F.expr(f"try_cast({name} AS {kind})"))
    merge_upsert(spark, typed, SILVER, ["pa_number"])

display(spark.sql(f"SELECT status, COUNT(*) AS authorizations FROM {SILVER} GROUP BY status ORDER BY status"))
