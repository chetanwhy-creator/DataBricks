# Databricks notebook source
# MAGIC %md
# MAGIC # 08 - Optimize
# MAGIC Compacts files and sorts by the columns used in Power BI filters.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")

from retail.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

spark.sql(f"OPTIMIZE {cfg.table('silver', 'sales')} ZORDER BY (sales_period, retailer_id)")
spark.sql(f"OPTIMIZE {cfg.table('gold', 'fact_monthly_sales')} ZORDER BY (sales_period, region)")
display(spark.sql(f"OPTIMIZE {cfg.table('gold', 'payout_ledger')} ZORDER BY (payout_period, payee_id)"))
