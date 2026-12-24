"""Silver-layer logic. Pure functions: DataFrame in, DataFrame out, so pytest can check them."""
from pyspark.sql import Window
from pyspark.sql import functions as F

# A B2 reversal carries no reference to the original authorization number. It is matched on
# what identifies the fill: pharmacy, prescription, fill number and date of service.
FILL_KEY = ["service_provider_id", "prescription_ref_number", "fill_number", "date_of_service"]
TXN_KEY = ["authorization_number", "transaction_code"]
MONEY = "decimal(12,2)"


def blank_to_null(col):
    return F.when(F.trim(col) == "", None).otherwise(F.trim(col))


def cast_claims(bronze):
    """Text -> proper types. try_cast gives NULL for bad values instead of failing the job;
    the quality rules then pick those NULLs up."""
    df = bronze
    for name in [c for c in bronze.columns if not c.startswith("_")]:
        df = df.withColumn(name, blank_to_null(F.col(name)))
    iso_date = "concat(substr(date_of_service,1,4),'-',substr(date_of_service,5,2),'-',substr(date_of_service,7,2))"
    return (
        df.withColumn("date_of_service", F.expr(f"CASE WHEN date_of_service RLIKE '^[0-9]{{8}}$' THEN try_cast({iso_date} AS DATE) END"))
        .withColumn("submitted_at", F.expr("try_cast(submitted_at AS TIMESTAMP)"))
        .withColumn("fill_number", F.expr("try_cast(fill_number AS INT)"))
        .withColumn("quantity_dispensed", F.expr("try_cast(quantity_dispensed AS DECIMAL(12,3))"))
        .withColumn("days_supply", F.expr("try_cast(days_supply AS INT)"))
        .withColumn("ingredient_cost_paid", F.expr(f"try_cast(ingredient_cost_paid AS {MONEY})"))
        .withColumn("dispensing_fee_paid", F.expr(f"try_cast(dispensing_fee_paid AS {MONEY})"))
        .withColumn("patient_pay_amount", F.expr(f"try_cast(patient_pay_amount AS {MONEY})"))
        .withColumn("total_amount_paid", F.expr(f"try_cast(total_amount_paid AS {MONEY})"))
    )


def split_duplicates(df):
    """Keeps the first copy of each transaction. Returns (unique rows, duplicate rows)."""
    first = Window.partitionBy(*TXN_KEY).orderBy("_ingested_at", "_source_file", "_row_id")
    ranked = df.withColumn("_rank", F.row_number().over(first))
    return ranked.where("_rank = 1").drop("_rank"), ranked.where("_rank > 1").drop("_rank")


def match_reversals(transactions):
    """Builds one row per B1 claim with its final status.

    Each approved B2 cancels the most recent PAID B1 of the same fill that was submitted
    before it. A fill can be billed, reversed and billed again, so matching on the fill
    alone is not enough: the submission time decides which claim is cancelled.
    """
    b1 = transactions.where("transaction_code = 'B1'")
    paid = b1.where("transaction_status = 'P'").select(
        *FILL_KEY, F.col("authorization_number").alias("claim_auth"), F.col("submitted_at").alias("claim_time"))
    b2 = transactions.where("transaction_code = 'B2' AND transaction_status = 'A'").select(
        *FILL_KEY, F.col("authorization_number").alias("reversal_auth"), F.col("submitted_at").alias("reversal_time"))

    candidates = paid.join(b2, FILL_KEY).where("claim_time <= reversal_time")
    latest_claim = Window.partitionBy("reversal_auth").orderBy(F.col("claim_time").desc(), F.col("claim_auth").desc())
    first_reversal = Window.partitionBy("claim_auth").orderBy("reversal_time", "reversal_auth")
    pairs = (
        candidates.withColumn("_c", F.row_number().over(latest_claim)).where("_c = 1")
        .withColumn("_r", F.row_number().over(first_reversal)).where("_r = 1")
        .select(F.col("claim_auth").alias("authorization_number"), "reversal_auth", "reversal_time")
    )
    status = (
        F.when(F.col("reversal_auth").isNotNull(), "REVERSED")
        .when(F.col("transaction_status") == "P", "PAID")
        .otherwise("REJECTED")
    )
    return (
        b1.join(pairs, "authorization_number", "left")
        .withColumn("claim_status", status)
        .withColumn("net_paid_amount", F.when(status == "PAID", F.col("total_amount_paid")).otherwise(F.lit(0)).cast(MONEY))
    )


def unmatched_reversals(transactions, claims):
    """Reversals still waiting for their billing claim. Re-checked on every run."""
    b2 = transactions.where("transaction_code = 'B2'")
    used = claims.where("reversal_auth IS NOT NULL").select(F.col("reversal_auth").alias("authorization_number"))
    return b2.join(used, "authorization_number", "left_anti")
