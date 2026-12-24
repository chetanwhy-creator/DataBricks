import json
import os

import pytest
from pyspark.sql import functions as F

from encompass import transforms as t
from encompass.api_checks import check_response
from encompass.validation import compare, row_differences, schema_check

DATA = os.path.join(os.path.dirname(__file__), "..", "data")


def readings(spark, *rows):
    """(asset, zone, time, battery) -> location readings"""
    schema = "asset_id string, zone_id string, facility_id string, zone_name string, zone_type string, event_ts string, battery_pct double"
    df = spark.createDataFrame([(a, z, "F01", z, "STORAGE" if z == "Z1" else "CARE", f"2025-03-03 {ts}", b) for a, z, ts, b in rows], schema)
    return df.withColumn("event_ts", F.col("event_ts").cast("timestamp"))


def visits(spark, *rows):
    result = t.zone_visits(readings(spark, *rows)).orderBy("asset_id", "visit_no").collect()
    return [(r.zone_id, r.readings, float(r.dwell_minutes)) for r in result]


def test_zone_change_starts_a_new_visit(spark):
    assert visits(spark, ("A", "Z1", "08:00:00", 90.0), ("A", "Z1", "08:15:00", 90.0), ("A", "Z2", "08:30:00", 90.0), ("A", "Z1", "08:45:00", 90.0)) == [
        ("Z1", 2, 15.0), ("Z2", 1, 0.0), ("Z1", 1, 0.0)]


@pytest.mark.parametrize("second, expected_visits", [("09:00:00", 1), ("09:00:01", 2)])
def test_gap_of_exactly_60_minutes_is_still_the_same_visit(spark, second, expected_visits):
    assert len(visits(spark, ("A", "Z1", "08:00:00", 90.0), ("A", "Z1", second, 90.0))) == expected_visits


def test_parse_events_handles_bad_values(spark):
    raw = spark.createDataFrame([("E1", "T", "G", "-50", "80.5", "2025-03-03 08:00:00", "f", None), ("E2", "T", "G", "x", None, "not-a-date", "f", None)],
                                "event_id string, tag_id string, gateway_id string, rssi string, battery_pct string, event_ts string, _source_file string, _ingested_at timestamp")
    good, bad = t.parse_events(raw).orderBy("event_id").collect()
    assert good.rssi == -50 and str(good.event_date) == "2025-03-03"
    assert bad.rssi is None and bad.event_ts is None


def test_strongest_signal_wins(spark):
    events = spark.createDataFrame([("E1", "T1", "G1", -80, "2025-03-03 08:00:00"), ("E2", "T1", "G2", -45, "2025-03-03 08:00:00"), ("E3", "T1", "GX", -10, "2025-03-03 08:00:00")],
                                   "event_id string, tag_id string, gateway_id string, rssi int, event_ts string")
    events = events.withColumn("event_ts", F.col("event_ts").cast("timestamp")).withColumn("event_date", F.to_date("event_ts")).withColumn("battery_pct", F.lit(50.0))
    tags = spark.createDataFrame([("T1", "A1")], "tag_id string, asset_id string")
    gateways = spark.createDataFrame([("G1", "Z1"), ("G2", "Z2")], "gateway_id string, zone_id string")
    zones = spark.createDataFrame([("Z1", "F01", "Storage", "STORAGE"), ("Z2", "F01", "ICU", "CARE")], "zone_id string, facility_id string, zone_name string, zone_type string")
    rows = t.location_readings(events, tags, gateways, zones).collect()
    assert [(r.event_id, r.zone_name) for r in rows] == [("E2", "ICU")]          # GX is unknown and is ignored


def test_asset_status(spark):
    assets = spark.createDataFrame([(a, a, "Pump") for a in ("OK", "LOW", "EDGE", "OFF", "NEVER")], "asset_id string, asset_name string, asset_type string")
    r = readings(spark, ("OK", "Z1", "12:00:00", 80.0), ("LOW", "Z1", "12:00:00", 19.9), ("EDGE", "Z1", "08:00:00", 20.0), ("OFF", "Z1", "07:59:59", 80.0))
    assert {x.asset_id: x.asset_status for x in t.asset_status(assets, r).collect()} == {
        "OK": "OK", "LOW": "LOW_BATTERY", "EDGE": "OK", "OFF": "OFFLINE", "NEVER": "NEVER_SEEN"}


@pytest.fixture(scope="module")
def pair(spark):
    schema = "id string, zone string, minutes decimal(18,2)"
    from decimal import Decimal as D
    old = spark.createDataFrame([("1", "ICU", D("10.50")), ("2", "Ward", D("20.00"))], schema)
    swapped = spark.createDataFrame([("1", "Ward", D("10.50")), ("2", "ICU", D("20.00"))], schema)
    return old, swapped


def test_equal_tables_pass(pair):
    assert all(r[-1] for r in compare("t", pair[0], pair[0], ["id"]))


def test_checksum_finds_values_swapped_between_rows(pair):
    failed = {(r[1], r[2]) for r in compare("t", *pair, ["id"]) if not r[-1]}
    assert failed == {("column_checksum", "zone")}                               # counts and sums alone would miss this
    diffs = {(r.row_key, r.legacy_value, r.lakehouse_value) for r in row_differences(*pair, ["id"]).collect()}
    assert diffs == {("1", "ICU", "Ward"), ("2", "Ward", "ICU")}


def test_schema_check_reports_missing_and_extra_columns(pair):
    rows = schema_check("t", [("id", "text"), ("minutes", "numeric"), ("visits", "integer")], pair[0])
    assert {(r[2], r[-1]) for r in rows} == {("id", True), ("minutes", True), ("visits", False), ("zone", False)}


def api(name):
    good = json.load(open(f"{DATA}/api_responses/assets_status.json", encoding="utf-8"))
    database = {i["asset_id"]: i for i in good["body"]["items"]}
    return [r for r in check_response(json.load(open(f"{DATA}/api_responses/{name}.json", encoding="utf-8")), database) if not r[-1]]


def test_correct_api_response_passes():
    assert api("assets_status") == []


def test_planted_api_defects_are_found():
    assert {(r[0], r[1]) for r in api("assets_status_defect")} == {
        ("total_matches_items", None), ("record_count_matches_database", None), ("value:zone_name", "AST0003"), ("schema:battery_pct", "AST0006")}


def test_api_bad_status_code():
    assert check_response({"status_code": 401, "body": {}}, {})[0][-1] is False
