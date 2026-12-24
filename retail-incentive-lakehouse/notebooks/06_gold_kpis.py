# Databricks notebook source
# MAGIC %md
# MAGIC # 06 - Gold: KPI tables for Power BI
# MAGIC Target achievement, payout cost, scheme effectiveness and top regions, plus the dimensions used by the report.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "retail")

from retail.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
s, g = (lambda n: cfg.table("silver", n)), (lambda n: cfg.table("gold", n))

# COMMAND ----------

# Region comes from the hierarchy version that was valid in the month of the sale (SCD2 as-of join).
tables = {
    "fact_monthly_sales": f"""
        SELECT x.sales_period, x.retailer_id, r.distributor_id, r.region, r.tier, x.product_category,
               SUM(x.signed_amount) AS net_sales,
               SUM(CASE WHEN x.txn_type = 'SALE' THEN x.signed_amount ELSE 0 END) AS gross_sales,
               SUM(CASE WHEN x.txn_type <> 'SALE' THEN -x.signed_amount ELSE 0 END) AS returned_amount
        FROM {s('sales')} x
        JOIN {s('retailers_scd2')} r ON r.retailer_id = x.retailer_id
             AND last_day(CAST(concat(x.sales_period, '-01') AS DATE)) BETWEEN r.effective_from AND r.effective_to
        GROUP BY x.sales_period, x.retailer_id, r.distributor_id, r.region, r.tier, x.product_category""",
    "dim_retailer": f"SELECT retailer_id, retailer_name, distributor_id, region, city, tier FROM {s('retailers_scd2')} WHERE is_current",
    "dim_distributor": f"SELECT distributor_id, distributor_name, region FROM {s('distributors')}",
    "dim_scheme": f"SELECT scheme_id, scheme_name, payee_type, product_category, calc_method FROM {s('schemes_scd2')} WHERE is_current",
}
kpis = {
    "kpi_target_achievement": f"""
        SELECT f.sales_period, f.region, f.product_category, COUNT(*) AS retailers, SUM(f.net_sales) AS net_sales, SUM(t.target_amount) AS target_amount,
               ROUND(100 * SUM(f.net_sales) / SUM(t.target_amount), 2) AS achievement_pct,
               COUNT_IF(f.net_sales >= t.target_amount) AS retailers_on_target
        FROM {g('fact_monthly_sales')} f
        JOIN {s('targets')} t ON t.period = f.sales_period AND t.retailer_id = f.retailer_id AND t.product_category = f.product_category
        GROUP BY f.sales_period, f.region, f.product_category""",
    "kpi_payout_cost": f"""
        WITH p AS (SELECT payout_period, SUM(CASE WHEN line_type = 'INCENTIVE' THEN payout_amount ELSE 0 END) AS incentives,
                          SUM(CASE WHEN line_type = 'COMMISSION' THEN payout_amount ELSE 0 END) AS commissions,
                          SUM(CASE WHEN line_type IN ('CLAWBACK', 'ADJUSTMENT') THEN payout_amount ELSE 0 END) AS clawbacks,
                          SUM(payout_amount) AS net_payout
                   FROM {g('payout_ledger')} GROUP BY payout_period),
             n AS (SELECT sales_period, SUM(net_sales) AS net_sales FROM {g('fact_monthly_sales')} GROUP BY sales_period)
        SELECT p.*, n.net_sales, ROUND(100 * p.net_payout / n.net_sales, 3) AS payout_pct_of_sales
        FROM p JOIN n ON n.sales_period = p.payout_period""",
    "kpi_scheme_effectiveness": f"""
        WITH x AS (SELECT l.scheme_id, l.sales_period, SUM(l.payout_amount) AS payout FROM {g('payout_ledger')} l
                   WHERE l.payee_type = 'RETAILER' GROUP BY l.scheme_id, l.sales_period),
             y AS (SELECT d.scheme_id, d.scheme_name, f.sales_period, SUM(f.net_sales) AS net_sales,
                          ROUND(100.0 * COUNT_IF(f.net_sales >= t.target_amount) / COUNT(*), 2) AS retailers_on_target_pct
                   FROM {g('fact_monthly_sales')} f JOIN {g('dim_scheme')} d ON d.product_category = f.product_category
                   JOIN {s('targets')} t ON t.period = f.sales_period AND t.retailer_id = f.retailer_id AND t.product_category = f.product_category
                   GROUP BY d.scheme_id, d.scheme_name, f.sales_period)
        SELECT y.scheme_id, y.scheme_name, y.sales_period, y.net_sales, x.payout, y.retailers_on_target_pct,
               ROUND(y.net_sales / NULLIF(x.payout, 0), 1) AS sales_per_rupee_paid,
               ROUND(100 * (y.net_sales / LAG(y.net_sales) OVER (PARTITION BY y.scheme_id ORDER BY y.sales_period) - 1), 2) AS sales_growth_pct
        FROM y JOIN x ON x.scheme_id = y.scheme_id AND x.sales_period = y.sales_period""",
    "kpi_top_regions": f"""
        SELECT sales_period, region, net_sales, achievement_pct, RANK() OVER (PARTITION BY sales_period ORDER BY achievement_pct DESC) AS region_rank
        FROM (SELECT sales_period, region, SUM(net_sales) AS net_sales, ROUND(100 * SUM(net_sales) / SUM(target_amount), 2) AS achievement_pct
              FROM {g('kpi_target_achievement')} GROUP BY sales_period, region)""",
}
for name, query in {**tables, **kpis}.items():
    spark.sql(query).write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(g(name))
    print("built", name)

# COMMAND ----------

display(spark.table(g("kpi_payout_cost")).orderBy("payout_period"))

# COMMAND ----------

display(spark.table(g("kpi_scheme_effectiveness")).orderBy("scheme_id", "sales_period"))

# COMMAND ----------

display(spark.table(g("kpi_top_regions")).orderBy("sales_period", "region_rank"))
