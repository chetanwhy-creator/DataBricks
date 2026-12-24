# Databricks notebook source
# MAGIC %md
# MAGIC # 04 - Silver: sales transactions
# MAGIC Cleanses sales, returns and cancellations, and links every return to the month of its original sale.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")

from pyspark.sql import functions as F

from retail.config import Config
from retail.delta_ops import get_watermark, merge_upsert, newer_than, set_watermark
from retail.transforms import cast_sales, deduplicate, validate_sales

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
CONTROL = cfg.table("silver", "pipeline_watermarks")
SALES = cfg.table("silver", "sales")

# COMMAND ----------

new_rows = newer_than(spark.table(cfg.table("bronze", "sales_transactions")), "_ingested_at", get_watermark(spark, CONTROL, "silver_sales"))
high_mark, new_count = new_rows.agg(F.max("_ingested_at"), F.count("*")).first()
print("New Bronze rows:", new_count)
if new_count == 0:
    dbutils.notebook.exit("No new data")

# COMMAND ----------

typed = cast_sales(new_rows)
unique, repeated = deduplicate(typed)

if spark.catalog.tableExists(SALES):
    existing = spark.table(SALES).select("txn_id", F.col("_row_id").alias("_existing_row"))
    compared = unique.join(existing, "txn_id", "left")
    repeated = repeated.unionByName(compared.where("_existing_row IS NOT NULL AND _existing_row <> _row_id").drop("_existing_row"))
    unique = compared.where("_existing_row IS NULL OR _existing_row = _row_id").drop("_existing_row")

# A return can only be valid if its original sale is known: either in this file or from an earlier month.
known_sales = unique.where("txn_type = 'SALE'").select("txn_id", F.date_format("txn_timestamp", "yyyy-MM").alias("sales_period"))
if spark.catalog.tableExists(SALES):
    known_sales = known_sales.unionByName(spark.table(SALES).where("txn_type = 'SALE'").select("txn_id", "sales_period")).distinct()

checked = validate_sales(unique, spark.table(cfg.table("silver", "retailers_scd2")), known_sales)

# COMMAND ----------

merge_upsert(spark, repeated.withColumn("detected_at", F.current_timestamp()), cfg.table("silver", "sales_duplicates"), ["_row_id"])
merge_upsert(spark, checked.where("size(failure_reasons) > 0").withColumn("quarantined_at", F.current_timestamp()), cfg.table("silver", "sales_quarantine"), ["_row_id"])
merge_upsert(spark, checked.where("size(failure_reasons) = 0").drop("failure_reasons").withColumn("updated_at", F.current_timestamp()), SALES, ["txn_id"])
set_watermark(spark, CONTROL, "silver_sales", high_mark)

# COMMAND ----------

display(spark.sql(f"""
    SELECT posting_period, sales_period, txn_type, COUNT(*) AS transactions, SUM(signed_amount) AS amount
    FROM {SALES} GROUP BY ALL ORDER BY posting_period, sales_period, txn_type
"""))

# COMMAND ----------

display(spark.sql(f"SELECT txn_id, txn_type, retailer_id, failure_reasons FROM {cfg.table('silver', 'sales_quarantine')} ORDER BY txn_id"))
