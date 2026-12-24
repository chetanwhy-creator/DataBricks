"""Cleansing rules for sales transactions."""
from pyspark.sql import Window
from pyspark.sql import functions as F

from .schemas import MONEY

CATEGORIES = ["Beverages", "Snacks", "Personal Care"]


def with_period(bronze):
    """The delivery month comes from the folder name: .../landing/2025-02/retailers.csv -> 2025-02"""
    return bronze.withColumn("period", F.regexp_extract("_source_file", r"/([0-9]{4}-[0-9]{2})/", 1))


def cast_sales(bronze):
    clean = lambda c: F.when(F.trim(c) == "", None).otherwise(F.trim(c))
    df = bronze
    for c in ["txn_id", "txn_type", "original_txn_id", "retailer_id", "product_category", "sku"]:
        df = df.withColumn(c, clean(F.col(c)))
    return (
        df.withColumn("txn_type", F.upper("txn_type"))
        .withColumn("quantity", F.expr("try_cast(quantity AS INT)"))
        .withColumn("unit_price", F.expr(f"try_cast(unit_price AS {MONEY})"))
        .withColumn("discount_amount", F.expr(f"try_cast(discount_amount AS {MONEY})"))
        .withColumn("net_amount", F.expr(f"try_cast(net_amount AS {MONEY})"))
        .withColumn("txn_timestamp", F.expr("try_cast(txn_timestamp AS TIMESTAMP)"))
    )


def deduplicate(sales):
    first = Window.partitionBy("txn_id").orderBy("_ingested_at", "_row_id")
    ranked = sales.withColumn("_rank", F.row_number().over(first))
    return ranked.where("_rank = 1").drop("_rank"), ranked.where("_rank > 1").drop("_rank")


def validate_sales(sales, known_retailers, known_sales):
    """Adds sales_period, signed_amount and failure_reasons.

    known_retailers: retailer_id
    known_sales:     txn_id, sales_period of every SALE available (this delivery and earlier ones)

    posting_period = month in which the row was posted
    sales_period   = month of the ORIGINAL sale. A March return of a January sale has
                     posting_period 2025-03 and sales_period 2025-01. This drives clawbacks.
    """
    originals = known_sales.select(F.col("txn_id").alias("original_txn_id"), F.col("sales_period").alias("_original_period"))
    retailers = known_retailers.select("retailer_id", F.lit(True).alias("_retailer_known")).distinct()
    df = sales.join(originals, "original_txn_id", "left").join(retailers, "retailer_id", "left")
    df = df.withColumn("posting_period", F.date_format("txn_timestamp", "yyyy-MM"))
    is_sale = F.col("txn_type") == "SALE"
    rules = {
        "S1_TXN_TYPE": F.col("txn_type").isin("SALE", "RETURN", "CANCEL"),
        "S2_UNKNOWN_RETAILER": F.col("_retailer_known"),
        "S3_CATEGORY": F.col("product_category").isin(*CATEGORIES),
        "S4_QUANTITY": F.col("quantity") > 0,
        "S5_AMOUNT_MISMATCH": F.abs(F.col("quantity") * F.col("unit_price") - F.col("discount_amount") - F.col("net_amount")) <= 0.01,
        "S6_TIMESTAMP": F.col("txn_timestamp").isNotNull(),
        "S7_ORIGINAL_SALE_MISSING": is_sale | F.col("_original_period").isNotNull(),
    }
    reasons = [F.when(~F.coalesce(ok, F.lit(False)), F.lit(name)) for name, ok in rules.items()]
    return (
        df.withColumn("sales_period", F.when(is_sale, F.col("posting_period")).otherwise(F.col("_original_period")))
        .withColumn("signed_amount", F.when(is_sale, F.col("net_amount")).otherwise(-F.col("net_amount")).cast(MONEY))
        .withColumn("failure_reasons", F.array_compact(F.array(*reasons)))
        .drop("_original_period", "_retailer_known")
    )
