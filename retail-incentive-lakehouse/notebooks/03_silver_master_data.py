# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Silver: master data with SCD Type 2
# MAGIC Keeps the full history of the retailer hierarchy and of the incentive schemes.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")

from pyspark.sql import functions as F

from retail.config import Config
from retail.delta_ops import get_watermark, merge_upsert, newer_than, set_watermark
from retail.schemas import MONEY
from retail.scd2 import apply_scd2
from retail.transforms import with_period

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
CONTROL = cfg.table("silver", "pipeline_watermarks")

# COMMAND ----------

# MAGIC %md
# MAGIC Each monthly file is a full snapshot. Months are applied one by one, oldest first,
# MAGIC because history only makes sense in the right order.

# COMMAND ----------

SCD2_SOURCES = {
    "retailers": ("retailer_id", ["retailer_name", "distributor_id", "region", "city", "tier"]),
    "schemes": ("scheme_id", ["scheme_name", "payee_type", "product_category", "calc_method", "slabs"]),
}
for name, (key, tracked) in SCD2_SOURCES.items():
    step = f"scd2_{name}"
    new_rows = with_period(newer_than(spark.table(cfg.table("bronze", name)), "_ingested_at", get_watermark(spark, CONTROL, step)))
    periods = [r.period for r in new_rows.select("period").distinct().orderBy("period").collect()]
    high_mark = new_rows.agg(F.max("_ingested_at")).first()[0]
    for period in periods:
        snapshot = new_rows.where(F.col("period") == period).dropDuplicates([key])
        apply_scd2(spark, snapshot, cfg.table("silver", f"{name}_scd2"), key, tracked, effective_from=f"{period}-01")
    set_watermark(spark, CONTROL, step, high_mark)
    print(f"{name}: applied {periods or 'nothing new'}")

# COMMAND ----------

# MAGIC %md
# MAGIC Distributors and targets need no history (targets already carry their month), so a normal upsert is enough.

# COMMAND ----------

latest = with_period(spark.table(cfg.table("bronze", "distributors")))
last_period = latest.agg(F.max("period")).first()[0]
merge_upsert(spark, latest.where(F.col("period") == last_period).select("distributor_id", "distributor_name", "region").distinct(),
             cfg.table("silver", "distributors"), ["distributor_id"])

targets = spark.table(cfg.table("bronze", "targets")).select(
    "period", "retailer_id", "product_category", F.expr(f"try_cast(target_amount AS {MONEY})").alias("target_amount")).distinct()
merge_upsert(spark, targets, cfg.table("silver", "targets"), ["period", "retailer_id", "product_category"])

# COMMAND ----------

# Retailers that changed: one row per version
display(spark.sql(f"""
    SELECT retailer_id, distributor_id, region, tier, effective_from, effective_to, is_current
    FROM {cfg.table('silver', 'retailers_scd2')}
    WHERE retailer_id IN (SELECT retailer_id FROM {cfg.table('silver', 'retailers_scd2')} GROUP BY retailer_id HAVING COUNT(*) > 1)
    ORDER BY retailer_id, effective_from
"""))
