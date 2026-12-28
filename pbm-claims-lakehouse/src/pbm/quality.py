"""The 9 data-quality rules. Each rule is a SQL condition that is TRUE for a good row."""
from pyspark.sql import functions as F

# NCPDP B2 reversals do not carry quantity, days supply or amounts, so those rules skip them.
RULES = {
    "R1_TRANSACTION_CODE": "transaction_code IN ('B1','B2')",
    "R2_NDC_FORMAT": "product_service_id RLIKE '^[0-9]{11}$'",
    "R3_MEMBER_ID": "cardholder_id RLIKE '^M[0-9]{9}$'",
    "R4_DATE_OF_SERVICE": "date_of_service IS NOT NULL AND date_of_service <= CAST(submitted_at AS DATE)",
    "R5_QUANTITY": "transaction_code = 'B2' OR quantity_dispensed > 0",
    "R6_DAYS_SUPPLY": "transaction_code = 'B2' OR days_supply BETWEEN 1 AND {max_days_supply}",
    "R7_PHARMACY_NPI": "service_provider_id RLIKE '^[0-9]{10}$'",
    "R8_REJECT_CODE_INTEGRITY": (
        "transaction_code = 'B2' "
        "OR (transaction_status = 'R' AND _reject_known IS NOT NULL) "
        "OR (transaction_status = 'P' AND reject_code IS NULL)"
    ),
    "R9_AMOUNT_TIE_OUT": (
        "transaction_code = 'B2' OR transaction_status = 'R' OR (total_amount_paid >= 0 AND "
        "total_amount_paid = ingredient_cost_paid + dispensing_fee_paid - patient_pay_amount)"
    ),
}


def apply_rules(claims, reject_codes, max_days_supply=365):
    """Adds failure_reasons: an array with the name of every rule the row breaks."""
    known = F.broadcast(reject_codes.select("reject_code", F.lit(1).alias("_reject_known")))
    checks = [
        # coalesce: a condition that evaluates to NULL counts as a failure
        F.when(~F.coalesce(F.expr(condition.replace("{max_days_supply}", str(int(max_days_supply)))), F.lit(False)), F.lit(name)) for name, condition in RULES.items()
    ]
    return (
        claims.join(known, "reject_code", "left")
        .withColumn("failure_reasons", F.array_compact(F.array(*checks)))
        .drop("_reject_known")
    )


def split_valid(checked):
    return checked.where("size(failure_reasons) = 0").drop("failure_reasons"), checked.where("size(failure_reasons) > 0")
