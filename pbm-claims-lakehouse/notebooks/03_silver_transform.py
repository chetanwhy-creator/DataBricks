# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Silver: clean, check, match
# MAGIC Types the columns, applies 9 data-quality rules, removes re-sent rows, and matches B2 reversals to their B1 claims.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")

from pyspark.sql import functions as F

from pbm.config import Config
from pbm.delta_ops import get_watermark, merge_upsert, newer_than, set_watermark, write_table
from pbm.quality import apply_rules, split_valid
from pbm.settings import get_number
from pbm.transforms import FILL_KEY, TXN_KEY, cast_claims, match_reversals, split_duplicates, unmatched_reversals

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
CONTROL = cfg.table("silver", "pipeline_watermarks")
TRANSACTIONS = cfg.table("silver", "claim_transactions")
CLAIMS = cfg.table("silver", "claims")
QUARANTINE = cfg.table("silver", "claims_quarantine")
DUPLICATES = cfg.table("silver", "claim_duplicates")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Read only rows that arrived since the last run (high watermark)

# COMMAND ----------

watermark = get_watermark(spark, CONTROL, "silver_claims")
new_rows = newer_than(spark.table(cfg.table("bronze", "claims_raw")), "_ingested_at", watermark)
high_mark, new_count = new_rows.agg(F.max("_ingested_at"), F.count("*")).first()
print(f"Previous watermark: {watermark} | new Bronze rows: {new_count}")

if new_count == 0:
    dbutils.notebook.exit("No new data")

new_rows = new_rows.where(F.col("_ingested_at") <= F.lit(high_mark))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Cast types and apply the 9 rules. Failing rows go to quarantine with every reason.

# COMMAND ----------

max_days_supply = get_number(spark, cfg.table("ops", "app_settings"), "max_days_supply")
checked = apply_rules(cast_claims(new_rows), spark.table(cfg.table("bronze", "ref_reject_codes")), max_days_supply)
valid, invalid = split_valid(checked)

# The quarantine keeps the ORIGINAL text values, so somebody can see what was wrong and fix it.
quarantined = (
    new_rows.join(invalid.select("_row_id", "failure_reasons"), "_row_id")
    .withColumn("quarantined_at", F.current_timestamp())
)
merge_upsert(spark, quarantined, QUARANTINE, ["_row_id"])

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Remove duplicates: inside this batch, and against rows loaded on earlier days

# COMMAND ----------

unique, repeated = split_duplicates(valid)

if spark.catalog.tableExists(TRANSACTIONS):
    existing = spark.table(TRANSACTIONS).select(*TXN_KEY, F.col("_row_id").alias("_existing_row"))
    compared = unique.join(existing, TXN_KEY, "left")
    already_loaded = compared.where("_existing_row IS NOT NULL AND _existing_row <> _row_id").drop("_existing_row")
    repeated = repeated.unionByName(already_loaded)
    unique = compared.where("_existing_row IS NULL OR _existing_row = _row_id").drop("_existing_row")

# Order matters: duplicates first. After the next MERGE "existing" would include this batch.
merge_upsert(spark, repeated.withColumn("detected_at", F.current_timestamp()), DUPLICATES, ["_row_id"])
merge_upsert(spark, unique, TRANSACTIONS, TXN_KEY)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Match reversals
# MAGIC A reversal may arrive days after its claim, or even before it. So for every fill touched today
# MAGIC the **whole history of that fill** is matched again, and only those claims are merged.

# COMMAND ----------

all_transactions = spark.table(TRANSACTIONS)
touched = valid.select(*FILL_KEY).distinct()
history = all_transactions.join(touched, FILL_KEY, "left_semi")

claims = match_reversals(history).withColumn("updated_at", F.current_timestamp())
merge_upsert(spark, claims, CLAIMS, ["authorization_number"])

write_table(unmatched_reversals(all_transactions, spark.table(CLAIMS)), cfg.table("silver", "unmatched_reversals"))

# COMMAND ----------

set_watermark(spark, CONTROL, "silver_claims", high_mark)

# COMMAND ----------

display(spark.sql(f"SELECT claim_status, COUNT(*) AS claims, SUM(net_paid_amount) AS net_paid FROM {CLAIMS} GROUP BY claim_status ORDER BY 1"))

# COMMAND ----------

display(spark.sql(f"""
    SELECT reason, COUNT(*) AS rows_failed
    FROM (SELECT explode(failure_reasons) AS reason FROM {QUARANTINE}) GROUP BY reason ORDER BY reason
"""))
