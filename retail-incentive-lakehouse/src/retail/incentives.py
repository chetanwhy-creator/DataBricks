"""Incentive and commission calculation.

SLAB (retailers)       achievement % = net sales / target. The WHOLE net sales amount earns
                       the rate of the slab that was reached.
TIERED (distributors)  each part of the sales earns the rate of its own band, like income tax.
CLAWBACK               later returns lower the net sales of an old month. The month is calculated
                       again and the difference to what was already paid is recovered.
"""
from pyspark.sql import functions as F

from .schemas import MONEY, SLABS_TYPE

LEDGER_KEY = ["payout_period", "sales_period", "payee_type", "payee_id", "scheme_id"]


def month_end(period_col):
    return F.last_day(F.to_date(F.concat(F.col(period_col), F.lit("-01"))))


def valid_on_period(facts, dimension, keys):
    """Joins the dimension version that was valid at the end of the sales month."""
    d = dimension.withColumnRenamed("effective_from", "_from").withColumnRenamed("effective_to", "_to").drop("row_hash", "is_current")
    return (
        facts.withColumn("_on", month_end("sales_period"))
        .join(d, keys)
        .where("_on BETWEEN _from AND _to")
        .drop("_on", "_to")
    )


def monthly_net_sales(sales, as_of_period):
    """Net sales per retailer, category and month, counting only returns posted up to as_of_period."""
    return (
        sales.where(F.col("posting_period") <= as_of_period)
        .groupBy("retailer_id", "product_category", "sales_period")
        .agg(F.sum("signed_amount").cast(MONEY).alias("net_sales"))
    )


def retailer_incentives(net_sales, targets, retailers, schemes):
    slabs = schemes.where("payee_type = 'RETAILER'").withColumn("slabs", F.from_json("slabs", SLABS_TYPE))
    t = targets.select(F.col("period").alias("sales_period"), "retailer_id", "product_category", "target_amount")
    base = net_sales.join(t, ["retailer_id", "product_category", "sales_period"], "left")
    base = valid_on_period(base, retailers.select("retailer_id", "distributor_id", "region", "effective_from", "effective_to"), ["retailer_id"]).drop("_from")
    base = base.withColumn("achievement_pct", F.when(F.col("target_amount") > 0, F.col("net_sales") * 100 / F.col("target_amount")).otherwise(0).cast("decimal(9,2)"))
    joined = valid_on_period(base, slabs.select("scheme_id", "product_category", "slabs", "effective_from", "effective_to"), ["product_category"])
    rate = F.expr(
        "coalesce(try_element_at(filter(slabs, x -> achievement_pct >= x.from_value AND (x.to_value IS NULL OR achievement_pct < x.to_value)), 1).rate_pct, 0D)"
    )
    return joined.withColumn("rate_pct", rate.cast("decimal(9,4)")).select(
        "sales_period", F.lit("RETAILER").alias("payee_type"), F.col("retailer_id").alias("payee_id"), "scheme_id", "product_category", "region",
        F.col("_from").alias("scheme_version"), "net_sales", F.col("target_amount").cast(MONEY).alias("target_amount"), "achievement_pct", "rate_pct",
        F.round(F.col("net_sales") * F.col("rate_pct") / 100, 2).cast(MONEY).alias("entitled_amount"),
    )


def distributor_commissions(net_sales, retailers, schemes):
    base = valid_on_period(net_sales, retailers.select("retailer_id", "distributor_id", "effective_from", "effective_to"), ["retailer_id"])
    totals = base.groupBy("sales_period", "distributor_id").agg(F.sum("net_sales").cast(MONEY).alias("net_sales"))
    tiers = schemes.where("payee_type = 'DISTRIBUTOR'").withColumn("slabs", F.from_json("slabs", SLABS_TYPE))
    joined = valid_on_period(totals.withColumn("product_category", F.lit("ALL")),
                             tiers.select("scheme_id", "product_category", "slabs", "effective_from", "effective_to"), ["product_category"])
    exploded = joined.withColumn("tier", F.explode("slabs"))
    sales = F.col("net_sales").cast("double")
    part = F.greatest(F.least(sales, F.coalesce(F.col("tier.to_value"), sales)) - F.col("tier.from_value"), F.lit(0.0))
    return (
        exploded.withColumn("_amount", part * F.col("tier.rate_pct") / 100)
        .groupBy("sales_period", "distributor_id", "scheme_id", "product_category", "_from", "net_sales")
        .agg(F.round(F.sum("_amount"), 2).cast(MONEY).alias("entitled_amount"))
        .select(
            "sales_period", F.lit("DISTRIBUTOR").alias("payee_type"), F.col("distributor_id").alias("payee_id"), "scheme_id", "product_category",
            F.lit(None).cast("string").alias("region"), F.col("_from").alias("scheme_version"), "net_sales",
            F.lit(None).cast(MONEY).alias("target_amount"), F.lit(None).cast("decimal(9,2)").alias("achievement_pct"),
            F.when(F.col("net_sales") > 0, F.col("entitled_amount") * 100 / F.col("net_sales")).otherwise(0).cast("decimal(9,4)").alias("rate_pct"),
            "entitled_amount",
        )
    )


def entitlements(sales, targets, retailers, schemes, as_of_period):
    """What every payee has earned for every month, given everything known at as_of_period."""
    net = monthly_net_sales(sales, as_of_period)
    return retailer_incentives(net, targets, retailers, schemes).unionByName(distributor_commissions(net, retailers, schemes))


def payout_lines(entitled, paid_before, payout_period):
    """Ledger lines for this payout run = entitlement minus everything paid in earlier runs.

    For the current month nothing was paid before, so the full amount is paid. For older months
    the difference is zero unless a return changed the result, and then it is negative.
    """
    paid = paid_before.groupBy("sales_period", "payee_type", "payee_id", "scheme_id").agg(F.sum("payout_amount").alias("previously_paid"))
    df = entitled.join(paid, ["sales_period", "payee_type", "payee_id", "scheme_id"], "left").withColumn(
        "previously_paid", F.coalesce("previously_paid", F.lit(0)).cast(MONEY))
    df = df.withColumn("payout_amount", (F.col("entitled_amount") - F.col("previously_paid")).cast(MONEY))
    line_type = (
        F.when(F.col("sales_period") == payout_period, F.when(F.col("payee_type") == "RETAILER", "INCENTIVE").otherwise("COMMISSION"))
        .when(F.col("payout_amount") < 0, "CLAWBACK").otherwise("ADJUSTMENT")
    )
    return (
        df.withColumn("payout_period", F.lit(payout_period)).withColumn("line_type", line_type)
        .where((F.col("sales_period") == payout_period) | (F.col("payout_amount") != 0))
    )
