"""Business settings that can be changed without changing code.

app_settings       the current value of every setting
config_change_log  who changed what, when, why, and the value before the change
A change is only possible with a reason and a ticket number, so the record is always complete.
"""
import csv

from pyspark.sql import functions as F

from .delta_ops import merge_upsert, write_table


def load_defaults(spark, table, path):
    """Adds settings that do not exist yet. Values that somebody changed are never overwritten."""
    with open(path, encoding="utf-8") as f:
        rows = [(r["setting_name"], r["setting_value"], r["description"]) for r in csv.DictReader(f)]
    df = spark.createDataFrame(rows, "setting_name string, setting_value string, description string")
    merge_upsert(spark, df.withColumn("updated_at", F.current_timestamp()), table, ["setting_name"], insert_only=True)


def get_number(spark, table, name):
    row = spark.table(table).where(F.col("setting_name") == name).first()
    if row is None:
        raise KeyError(f"Setting '{name}' does not exist in {table}")
    return float(row.setting_value)


def change_setting(spark, table, log_table, name, new_value, ticket, reason, changed_by):
    """Validates the change, writes the log entry, then changes the value. Returns the old value."""
    if not ticket.strip() or not reason.strip():
        raise ValueError("A configuration change needs a ticket number and a reason")
    if float(new_value) < 0:
        raise ValueError("The new value must be zero or higher")
    current = spark.table(table).where(F.col("setting_name") == name).first()
    if current is None:
        raise KeyError(f"Setting '{name}' does not exist in {table}")
    old_value = current.setting_value
    log = spark.createDataFrame([(name, old_value, str(new_value), ticket, reason, changed_by)],
                                "setting_name string, old_value string, new_value string, ticket string, reason string, changed_by string")
    write_table(log.withColumn("changed_at", F.current_timestamp()), log_table, mode="append")
    changed = spark.createDataFrame([(name, str(new_value), current.description)], "setting_name string, setting_value string, description string")
    merge_upsert(spark, changed.withColumn("updated_at", F.current_timestamp()), table, ["setting_name"])
    return old_value
