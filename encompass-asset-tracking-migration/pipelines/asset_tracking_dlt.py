# Databricks notebook source
# MAGIC %md
# MAGIC # Asset tracking - Delta Live Tables pipeline
# MAGIC Replaces the six legacy SQL jobs. Delta Live Tables is now called *Lakeflow Spark Declarative Pipelines*;
# MAGIC the `dlt` module works in both.
# MAGIC
# MAGIC This file is the source of a **pipeline**. It cannot be run as a normal notebook.
# MAGIC The order of the tables is worked out by Databricks from the `dlt.read` calls.

# COMMAND ----------

import os
import sys

import dlt

# The bundle passes the folder of the Python package. "../src" is the fallback for a manually created pipeline.
for folder in (spark.conf.get("encompass.source_path"), os.path.abspath("../src")):
    if os.path.isdir(folder):
        sys.path.append(folder)

from encompass import ingest
from encompass import transforms as t

LANDING = spark.conf.get("encompass.landing_path")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bronze

# COMMAND ----------

@dlt.table(name="bronze_device_events", comment="Gateway events exactly as received", table_properties={"quality": "bronze"})
def bronze_device_events():
    return ingest.read_new_files(spark, f"{LANDING}/events", "json", t.EVENT_COLUMNS)


def master_table(name):
    @dlt.table(name=f"bronze_{name}", comment=f"Master data: {name}", table_properties={"quality": "bronze"})
    def load():
        return spark.read.option("header", "true").csv(f"{LANDING}/master/{name}.csv")


for master in ("facilities", "zones", "gateways", "assets", "tags"):
    master_table(master)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver
# MAGIC `expect_all_or_drop` removes bad rows and counts them per rule. The counts are shown in the pipeline graph.

# COMMAND ----------

@dlt.table(
    name="silver_device_events",
    comment="Typed and validated events (legacy: stg_device_events)",
    partition_cols=["event_date"],
    table_properties={"quality": "silver", "pipelines.autoOptimize.zOrderCols": "tag_id,event_ts"},
)
@dlt.expect_all_or_drop(t.EXPECTATIONS)
@dlt.expect("battery_in_range", "battery_pct BETWEEN 0 AND 100")
def silver_device_events():
    return t.parse_events(dlt.read_stream("bronze_device_events"))


@dlt.table(name="silver_location_readings", comment="Strongest reading per tag and time (legacy: trf_location_readings)", table_properties={"quality": "silver"})
def silver_location_readings():
    events = t.deduplicate_events(dlt.read("silver_device_events"))
    return t.location_readings(events, dlt.read("bronze_tags"), dlt.read("bronze_gateways"), dlt.read("bronze_zones"))


@dlt.table(name="silver_zone_visits", comment="Readings grouped into visits (legacy: trf_zone_visits)", table_properties={"quality": "silver"})
@dlt.expect_or_fail("no_negative_dwell", "dwell_minutes >= 0")
def silver_zone_visits():
    return t.zone_visits(dlt.read("silver_location_readings"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Gold

# COMMAND ----------

@dlt.table(name="gold_asset_status", comment="Last location and health of every asset (legacy: rpt_asset_status)", table_properties={"quality": "gold"})
@dlt.expect_or_fail("asset_id_present", "asset_id IS NOT NULL")
def gold_asset_status():
    return t.asset_status(dlt.read("bronze_assets"), dlt.read("silver_location_readings"))


@dlt.table(name="gold_zone_dwell_daily", comment="Dwell time per zone and day (legacy: rpt_zone_dwell_daily)", table_properties={"quality": "gold"})
def gold_zone_dwell_daily():
    return t.zone_dwell_daily(dlt.read("silver_zone_visits"), dlt.read("bronze_facilities"))


@dlt.table(name="gold_asset_utilization_daily", comment="Time in care zones per asset and day (legacy: rpt_asset_utilization_daily)", table_properties={"quality": "gold"})
def gold_asset_utilization_daily():
    return t.asset_utilization_daily(dlt.read("silver_zone_visits"), dlt.read("bronze_assets"))
