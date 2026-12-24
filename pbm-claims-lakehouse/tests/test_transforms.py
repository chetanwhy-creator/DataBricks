from datetime import date, datetime
from decimal import Decimal

import pytest
from pyspark.sql import functions as F

from pbm.quality import RULES, apply_rules, split_valid
from pbm.schemas import CLAIM_COLUMNS
from pbm.transforms import cast_claims, match_reversals, split_duplicates, unmatched_reversals

GOOD = dict(
    authorization_number="A000000001", transaction_code="B1", transaction_status="P", bin_number="999001", pcn="ALOHAFFS",
    group_id="GRPA1", cardholder_id="M000000001", service_provider_id="1900000001", prescriber_id="1500000001",
    prescription_ref_number="7000001", fill_number="0", date_of_service="20250101", product_service_id="99999100010",
    quantity_dispensed="60", days_supply="30", ingredient_cost_paid="3.00", dispensing_fee_paid="10.13",
    patient_pay_amount="0.00", total_amount_paid="13.13", reject_code="", submitted_at="2025-01-01 10:00:00",
)


def bronze(spark, *overrides):
    """One Bronze row per dict of overrides, on top of a valid claim."""
    rows = []
    for i, change in enumerate(overrides):
        row = {**GOOD, **change}
        rows.append(tuple(row[c] for c in CLAIM_COLUMNS) + ("file1.csv", datetime(2025, 1, 2), f"row{i}"))
    schema = ", ".join(f"{c} string" for c in CLAIM_COLUMNS) + ", _source_file string, _ingested_at timestamp, _row_id string"
    return spark.createDataFrame(rows, schema)


def reversal(auth, time, **extra):
    empty = dict.fromkeys(["quantity_dispensed", "days_supply", "ingredient_cost_paid", "dispensing_fee_paid", "patient_pay_amount", "total_amount_paid"], "")
    return dict(authorization_number=auth, transaction_code="B2", transaction_status="A", submitted_at=time, **{**empty, **extra})


@pytest.fixture(scope="module")
def reject_codes(spark):
    return spark.createDataFrame([("75", "Prior Authorization Required"), ("79", "Refill Too Soon")], "reject_code string, reject_description string")


def test_cast_types(spark):
    row = cast_claims(bronze(spark, {})).first()
    assert row.date_of_service == date(2025, 1, 1)
    assert row.quantity_dispensed == Decimal("60.000")
    assert row.total_amount_paid == Decimal("13.13")
    assert row.reject_code is None                       # empty text becomes NULL


def test_bad_values_become_null_instead_of_failing(spark):
    row = cast_claims(bronze(spark, dict(date_of_service="20251399", quantity_dispensed="ABC"))).first()
    assert row.date_of_service is None and row.quantity_dispensed is None


def test_valid_rows_pass_every_rule(spark, reject_codes):
    rows = bronze(spark, {}, dict(transaction_status="R", reject_code="75", total_amount_paid="0.00"), reversal("A2", "2025-01-01 11:00:00"))
    valid, invalid = split_valid(apply_rules(cast_claims(rows), reject_codes))
    assert (valid.count(), invalid.count()) == (3, 0)


@pytest.mark.parametrize("rule, change", [
    ("R1_TRANSACTION_CODE", dict(transaction_code="B9")),
    ("R2_NDC_FORMAT", dict(product_service_id="999991000")),
    ("R3_MEMBER_ID", dict(cardholder_id="")),
    ("R4_DATE_OF_SERVICE", dict(date_of_service="20270101")),
    ("R5_QUANTITY", dict(quantity_dispensed="0")),
    ("R6_DAYS_SUPPLY", dict(days_supply="999")),
    ("R7_PHARMACY_NPI", dict(service_provider_id="12AB")),
    ("R8_REJECT_CODE_INTEGRITY", dict(transaction_status="R", reject_code="ZZ")),
    ("R9_AMOUNT_TIE_OUT", dict(total_amount_paid="23.13")),
])
def test_each_rule_catches_its_own_problem(spark, reject_codes, rule, change):
    row = apply_rules(cast_claims(bronze(spark, change)), reject_codes).first()
    assert row.failure_reasons == [rule]


def test_all_failure_reasons_are_recorded(spark, reject_codes):
    row = apply_rules(cast_claims(bronze(spark, dict(product_service_id="BAD", days_supply="0", cardholder_id=""))), reject_codes).first()
    assert set(row.failure_reasons) == {"R2_NDC_FORMAT", "R3_MEMBER_ID", "R6_DAYS_SUPPLY"}
    assert len(RULES) == 9


def test_duplicates_keep_one_copy(spark):
    unique, repeated = split_duplicates(cast_claims(bronze(spark, {}, {}, dict(authorization_number="A9"))))
    assert (unique.count(), repeated.count()) == (2, 1)


def statuses(spark, *rows):
    result = match_reversals(cast_claims(bronze(spark, *rows)))
    return {r.authorization_number: (r.claim_status, r.net_paid_amount) for r in result.collect()}


def test_reversal_cancels_the_claim(spark):
    assert statuses(spark, {}, reversal("A2", "2025-01-03 09:00:00")) == {"A000000001": ("REVERSED", Decimal("0.00"))}


def test_rebill_after_reversal_stays_paid(spark):
    result = statuses(spark, {}, reversal("A2", "2025-01-01 11:00:00"), dict(authorization_number="A3", submitted_at="2025-01-01 11:10:00"))
    assert result["A000000001"][0] == "REVERSED"
    assert result["A3"] == ("PAID", Decimal("13.13"))


def test_rejected_claim_is_never_reversed(spark):
    result = statuses(spark, dict(transaction_status="R", reject_code="79", total_amount_paid="0.00"), reversal("A2", "2025-01-01 11:00:00"))
    assert result["A000000001"][0] == "REJECTED"


def test_reversal_without_claim_is_reported(spark):
    txns = cast_claims(bronze(spark, {}, reversal("A2", "2025-01-01 11:00:00", prescription_ref_number="555")))
    assert [r.authorization_number for r in unmatched_reversals(txns, match_reversals(txns)).collect()] == ["A2"]
