import json
from datetime import date
from decimal import Decimal as D

import pytest
from pyspark.sql import functions as F

from retail.incentives import distributor_commissions, payout_lines, retailer_incentives
from retail.transforms import validate_sales

SLABS = json.dumps([dict(from_value=0, to_value=80, rate_pct=0), dict(from_value=80, to_value=100, rate_pct=1.5), dict(from_value=100, to_value=None, rate_pct=3)])
MARCH = json.dumps([dict(from_value=0, to_value=None, rate_pct=10)])
TIERS = json.dumps([dict(from_value=0, to_value=200000, rate_pct=0.5), dict(from_value=200000, to_value=500000, rate_pct=1), dict(from_value=500000, to_value=None, rate_pct=1.5)])


@pytest.fixture(scope="module")
def schemes(spark):
    return spark.createDataFrame([
        ("SCH-BEV", "RETAILER", "Beverages", SLABS, date(2025, 1, 1), date(2025, 2, 28)),
        ("SCH-BEV", "RETAILER", "Beverages", MARCH, date(2025, 3, 1), date(9999, 12, 31)),
        ("SCH-DIST", "DISTRIBUTOR", "ALL", TIERS, date(2025, 1, 1), date(9999, 12, 31)),
    ], "scheme_id string, payee_type string, product_category string, slabs string, effective_from date, effective_to date")


@pytest.fixture(scope="module")
def retailers(spark):
    return spark.createDataFrame([
        ("R1", "D1", "South", date(2025, 1, 1), date(2025, 1, 31)),       # R1 moved from D1 to D2 in February
        ("R1", "D2", "West", date(2025, 2, 1), date(9999, 12, 31)),
        ("R2", "D1", "South", date(2025, 1, 1), date(9999, 12, 31)),
    ], "retailer_id string, distributor_id string, region string, effective_from date, effective_to date")


def net(spark, *rows):
    return spark.createDataFrame([(r, "Beverages", p, D(a)) for r, p, a in rows], "retailer_id string, product_category string, sales_period string, net_sales decimal(18,2)")


def targets(spark, *rows):
    return spark.createDataFrame([(p, r, "Beverages", D(t)) for r, p, t in rows], "period string, retailer_id string, product_category string, target_amount decimal(18,2)")


@pytest.mark.parametrize("sales, expected", [
    ("-500.00", "0.00"),       # returns exceed sales -> no slab applies, no error
    ("7999.00", "0.00"),       # 79.99 % -> below the first paying slab
    ("8000.00", "120.00"),     # exactly 80 % -> 1.5 %
    ("9999.00", "149.99"),     # 99.99 % -> still 1.5 %
    ("10000.00", "300.00"),    # exactly 100 % -> 3 % on the whole amount
])
def test_slab_boundaries(spark, retailers, schemes, sales, expected):
    row = retailer_incentives(net(spark, ("R2", "2025-01", sales)), targets(spark, ("R2", "2025-01", "10000")), retailers, schemes).first()
    assert row.entitled_amount == D(expected)


def test_scheme_version_follows_the_sales_month(spark, retailers, schemes):
    sales = net(spark, ("R2", "2025-02", "10000"), ("R2", "2025-03", "10000"))
    rows = retailer_incentives(sales, targets(spark, ("R2", "2025-02", "10000"), ("R2", "2025-03", "10000")), retailers, schemes)
    assert {r.sales_period: r.entitled_amount for r in rows.collect()} == {"2025-02": D("300.00"), "2025-03": D("1000.00")}


def test_missing_target_pays_nothing(spark, retailers, schemes):
    row = retailer_incentives(net(spark, ("R2", "2025-01", "10000")), targets(spark, ("R9", "2025-01", "1")), retailers, schemes).first()
    assert row.entitled_amount == D("0.00")


@pytest.mark.parametrize("sales, expected", [
    ("200000", "1000.00"),     # 200000 x 0.5 %
    ("300000", "2000.00"),     # + 100000 x 1 %
    ("600000", "5500.00"),     # 1000 + 3000 + 100000 x 1.5 %
])
def test_tiered_commission(spark, retailers, schemes, sales, expected):
    row = distributor_commissions(net(spark, ("R2", "2025-01", sales)), retailers, schemes).first()
    assert row.entitled_amount == D(expected)


def test_commission_goes_to_the_distributor_of_that_month(spark, retailers, schemes):
    rows = distributor_commissions(net(spark, ("R1", "2025-01", "1000"), ("R1", "2025-02", "1000")), retailers, schemes)
    assert {r.sales_period: r.payee_id for r in rows.collect()} == {"2025-01": "D1", "2025-02": "D2"}


def test_clawback_is_the_difference_to_what_was_paid(spark):
    schema = "sales_period string, payee_type string, payee_id string, scheme_id string, entitled_amount decimal(18,2)"
    entitled = spark.createDataFrame([("2025-01", "RETAILER", "R1", "S", D("120")), ("2025-01", "RETAILER", "R2", "S", D("50")), ("2025-02", "RETAILER", "R1", "S", D("200"))], schema)
    paid = spark.createDataFrame([("2025-01", "RETAILER", "R1", "S", D("300")), ("2025-01", "RETAILER", "R2", "S", D("50"))], schema.replace("entitled", "payout"))
    lines = {(r.sales_period, r.payee_id): (r.line_type, r.payout_amount) for r in payout_lines(entitled, paid, "2025-02").collect()}
    assert lines == {("2025-01", "R1"): ("CLAWBACK", D("-180.00")), ("2025-02", "R1"): ("INCENTIVE", D("200.00"))}   # R2 is unchanged: no line


def test_sales_rules_and_return_period(spark):
    schema = "txn_id string, txn_type string, original_txn_id string, retailer_id string, product_category string, quantity int, unit_price decimal(18,2), discount_amount decimal(18,2), net_amount decimal(18,2), txn_timestamp string"
    sales = spark.createDataFrame([
        ("T1", "SALE", None, "R1", "Snacks", 2, D("10"), D("0"), D("20"), "2025-01-10 10:00:00"),
        ("T2", "RETURN", "T1", "R1", "Snacks", 2, D("10"), D("0"), D("20"), "2025-03-02 10:00:00"),
        ("T3", "RETURN", "T999", "R1", "Snacks", 2, D("10"), D("0"), D("20"), "2025-03-02 10:00:00"),
        ("T4", "SALE", None, "R9", "Toys", -1, D("10"), D("0"), D("5"), None),
    ], schema).withColumn("txn_timestamp", F.col("txn_timestamp").cast("timestamp"))
    known = spark.createDataFrame([("T1", "2025-01")], "txn_id string, sales_period string")
    rows = {r.txn_id: r for r in validate_sales(sales, spark.createDataFrame([("R1",)], "retailer_id string"), known).collect()}
    assert rows["T1"].failure_reasons == [] and rows["T1"].signed_amount == D("20.00")
    assert (rows["T2"].posting_period, rows["T2"].sales_period, rows["T2"].signed_amount) == ("2025-03", "2025-01", D("-20.00"))
    assert rows["T3"].failure_reasons == ["S7_ORIGINAL_SALE_MISSING"]
    assert set(rows["T4"].failure_reasons) == {"S2_UNKNOWN_RETAILER", "S3_CATEGORY", "S4_QUANTITY", "S5_AMOUNT_MISMATCH", "S6_TIMESTAMP"}
