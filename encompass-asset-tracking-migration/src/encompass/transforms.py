"""The six legacy SQL jobs, rewritten as PySpark functions.

Each function names the legacy file it replaces. They are pure functions, so pytest can test
them without Databricks, and the Delta Live Tables pipeline only has to call them.
"""
from pyspark.sql import Window
from pyspark.sql import functions as F

EVENT_COLUMNS = ["event_id", "tag_id", "gateway_id", "rssi", "battery_pct", "event_ts"]
VISIT_GAP_MINUTES = 60
OFFLINE_HOURS = 4
LOW_BATTERY_PCT = 20

# The WHERE clause of the legacy staging job, one named rule per condition.
# In the pipeline these become expectations, so dropped rows are counted per rule instead of vanishing.
EXPECTATIONS = {
    "valid_event_id": "event_id IS NOT NULL",
    "valid_tag": "tag_id IS NOT NULL",
    "valid_timestamp": "event_ts IS NOT NULL",
    "valid_signal": "rssi BETWEEN -120 AND 0",
}


def seconds(col):
    return F.unix_timestamp(col)


def parse_events(bronze):
    """legacy: 01_stg_device_events.sql (types)"""
    return bronze.select(
        "event_id", "tag_id", "gateway_id",
        F.expr("try_cast(rssi AS INT)").alias("rssi"),
        F.expr("try_cast(battery_pct AS DECIMAL(5,1))").alias("battery_pct"),
        F.expr("CASE WHEN event_ts RLIKE '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}$' THEN try_cast(event_ts AS TIMESTAMP) END").alias("event_ts"),
        "_source_file", "_ingested_at",
    ).withColumn("event_date", F.to_date("event_ts"))


def deduplicate_events(events):
    """legacy: 01_stg_device_events.sql (DISTINCT ON event_id)"""
    first = Window.partitionBy("event_id").orderBy("event_ts", "gateway_id")
    return events.withColumn("_rn", F.row_number().over(first)).where("_rn = 1").drop("_rn")


def location_readings(events, tags, gateways, zones):
    """legacy: 02_trf_location_readings.sql. Strongest signal wins. The three small tables are broadcast."""
    lookup = gateways.select("gateway_id", "zone_id").join(F.broadcast(zones), "zone_id")
    joined = (
        events.join(F.broadcast(tags.select("tag_id", "asset_id")), "tag_id")
        .join(F.broadcast(lookup), "gateway_id")
    )
    strongest = Window.partitionBy("tag_id", "event_ts").orderBy(F.col("rssi").desc(), "event_id")
    return (
        joined.withColumn("_rn", F.row_number().over(strongest)).where("_rn = 1")
        .select("event_id", "tag_id", "asset_id", "zone_id", "facility_id", "zone_name", "zone_type", "rssi", "battery_pct", "event_ts", "event_date")
    )


def zone_visits(readings):
    """legacy: 03_trf_zone_visits.sql. Gaps-and-islands: single readings become visits."""
    by_asset = Window.partitionBy("asset_id").orderBy("event_ts")
    gap = seconds("event_ts") - seconds(F.lag("event_ts").over(by_asset))
    changed = ~F.lag("zone_id").over(by_asset).eqNullSafe(F.col("zone_id"))
    is_new = F.when(changed | (gap > VISIT_GAP_MINUTES * 60), 1).otherwise(0)
    numbered = readings.withColumn("_new", is_new).withColumn("visit_no", F.sum("_new").over(by_asset).cast("int"))
    return (
        numbered.groupBy("asset_id", "visit_no", "zone_id", "facility_id", "zone_name", "zone_type")
        .agg(F.min("event_ts").alias("visit_start"), F.max("event_ts").alias("visit_end"), F.count("*").cast("int").alias("readings"))
        .withColumn("dwell_minutes", F.round((seconds("visit_end") - seconds("visit_start")).cast("decimal(18,6)") / 60, 2).cast("decimal(18,2)"))
    )


def asset_status(assets, readings):
    """legacy: 04_rpt_asset_status.sql"""
    newest = Window.partitionBy("asset_id").orderBy(F.col("event_ts").desc())
    last = readings.withColumn("_rn", F.row_number().over(newest)).where("_rn = 1").select(
        "asset_id", "zone_id", "zone_name", F.col("event_ts").alias("last_seen_at"), "battery_pct")
    clock = readings.agg(F.max("event_ts").alias("now_ts"))
    status = (
        F.when(F.col("last_seen_at").isNull(), "NEVER_SEEN")
        .when(seconds("now_ts") - seconds("last_seen_at") > OFFLINE_HOURS * 3600, "OFFLINE")
        .when(F.col("battery_pct") < LOW_BATTERY_PCT, "LOW_BATTERY")
        .otherwise("OK")
    )
    return (
        assets.join(last, "asset_id", "left").crossJoin(clock).withColumn("asset_status", status)
        .select("asset_id", "asset_name", "asset_type", "zone_id", "zone_name", "last_seen_at", "battery_pct", "asset_status")
    )


def zone_dwell_daily(visits, facilities):
    """legacy: 05_rpt_zone_dwell_daily.sql. A visit over midnight stays on its start day, as before."""
    return (
        visits.join(F.broadcast(facilities.select("facility_id", "facility_name")), "facility_id")
        .groupBy(F.to_date("visit_start").alias("report_date"), "facility_id", "facility_name", "zone_id", "zone_name")
        .agg(
            F.count("*").cast("int").alias("visits"),
            F.countDistinct("asset_id").cast("int").alias("distinct_assets"),
            F.sum("dwell_minutes").cast("decimal(18,2)").alias("total_dwell_minutes"),
            F.round(F.avg("dwell_minutes"), 2).cast("decimal(18,2)").alias("avg_dwell_minutes"),
        )
    )


def asset_utilization_daily(visits, assets):
    """legacy: 06_rpt_asset_utilization_daily.sql"""
    in_care = F.sum(F.when(F.col("zone_type") == "CARE", F.col("dwell_minutes")).otherwise(0))
    total = F.sum("dwell_minutes")
    return (
        visits.join(F.broadcast(assets.select("asset_id", "asset_type")), "asset_id")
        .groupBy(F.to_date("visit_start").alias("report_date"), "asset_id", "asset_type")
        .agg(total.cast("decimal(18,2)").alias("tracked_minutes"), in_care.cast("decimal(18,2)").alias("in_care_minutes"))
        .withColumn("utilization_pct", F.when(F.col("tracked_minutes") > 0, F.round(100 * F.col("in_care_minutes") / F.col("tracked_minutes"), 2)).otherwise(0).cast("decimal(18,2)"))
    )
