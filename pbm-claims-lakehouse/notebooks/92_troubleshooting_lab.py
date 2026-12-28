# Databricks notebook source
# MAGIC %md
# MAGIC # 92 - Troubleshooting lab
# MAGIC Four typical production problems on small lab tables. For each one: see the symptom, find the cause yourself, then run the fix.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")
dbutils.widgets.dropdown("scenario", "duplicate_merge", ["duplicate_merge", "bad_cast", "stuck_watermark", "small_files"])
dbutils.widgets.dropdown("step", "symptom", ["symptom", "fix"])

from pyspark.sql import functions as F

from pbm.config import Config
from pbm.delta_ops import get_watermark, newer_than, set_watermark, write_table

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
scenario, step = dbutils.widgets.get("scenario"), dbutils.widgets.get("step")
lab = lambda n: cfg.table("ops", f"lab_{n}")

# COMMAND ----------

# MAGIC %md
# MAGIC **How to use it:** choose a scenario, keep `step = symptom`, and run all. Write down what you think the cause is and how you
# MAGIC would prove it. Then choose `step = fix`. Method for every problem: *symptom > scope > last change > cause > fix > proof > prevention.*

# COMMAND ----------

if scenario == "duplicate_merge":
    # Symptom: the MERGE fails, although it worked yesterday
    spark.createDataFrame([("A1", 10.0)], "auth string, amount double").write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(lab("target"))
    source = spark.createDataFrame([("A1", 11.0, 1), ("A1", 12.0, 2)], "auth string, amount double, version int")
    if step == "fix":
        # Cause: the source has two rows for one key, so Delta cannot decide which value to write.
        # Fix: keep one row per key before the MERGE (src/pbm/transforms.py does this in split_duplicates).
        source = source.orderBy(F.col("version").desc()).limit(1)
    source.select("auth", "amount").createOrReplaceTempView("lab_source")
    try:
        spark.sql(f"MERGE INTO {lab('target')} t USING lab_source s ON t.auth = s.auth WHEN MATCHED THEN UPDATE SET * WHEN NOT MATCHED THEN INSERT *").collect()
        print("MERGE worked. Rows:", [tuple(r) for r in spark.table(lab("target")).collect()])
    except Exception as error:
        print("MERGE FAILED:", str(error)[:300])
        print("\nYour turn: which query on the source shows the problem?")

# COMMAND ----------

if scenario == "bad_cast":
    # Symptom: one bad value stops the whole load
    raw = spark.createDataFrame([("C1", "30"), ("C2", "ABC"), ("C3", "60")], "claim string, quantity string")
    expression = "CAST(quantity AS INT)" if step == "symptom" else "try_cast(quantity AS INT)"
    try:
        rows = raw.select("claim", F.expr(expression).alias("quantity")).collect()
        print("Rows:", [tuple(r) for r in rows])
        print("Bad values are NULL now. A quality rule must report them, otherwise the problem is only hidden.")
    except Exception as error:
        print("LOAD FAILED:", str(error)[:300])
        print("\nYour turn: why does one row stop all rows, and where should the bad row go?")

# COMMAND ----------

if scenario == "stuck_watermark":
    # Symptom: the job is green every day, but no new data arrives. The most dangerous kind of failure.
    data = spark.createDataFrame([("C1", "2025-01-01 08:00:00"), ("C2", "2025-01-02 08:00:00")], "claim string, ts string").select("claim", F.col("ts").cast("timestamp").alias("_ingested_at"))
    future = spark.sql("SELECT TIMESTAMP'2099-01-01 00:00:00'").first()[0]
    set_watermark(spark, lab("watermarks"), "lab", future)
    if step == "fix":
        # Cause: a wrong date was stored as watermark, so every real row looks old.
        # Fix: set it back to the last correct value. The replay is harmless because the writes are MERGEs.
        # Prevention: notebook 08_monitor checks "hours since last load" and "rows waiting for Silver".
        set_watermark(spark, lab("watermarks"), "lab", spark.sql("SELECT TIMESTAMP'2025-01-01 08:00:00'").first()[0])
    watermark = get_watermark(spark, lab("watermarks"), "lab")
    print(f"Rows in the source: {data.count()} | watermark: {watermark} | rows selected as new: {newer_than(data, '_ingested_at', watermark).count()}")
    if step == "symptom":
        print("\nYour turn: the job has no error. Which table do you look at first?")

# COMMAND ----------

if scenario == "small_files":
    # Symptom: a small table is slow to read. Cause: many tiny files, one per small write.
    if step == "symptom":
        for i in range(20):
            write_table(spark.range(i * 10, i * 10 + 10).withColumnRenamed("id", "claim_no"), lab("small_files"), mode="overwrite" if i == 0 else "append")
        print("200 rows were written in 20 small batches.")
    else:
        # Fix: OPTIMIZE rewrites them into few large files. Prevention: fewer, larger writes, or predictive optimization.
        spark.sql(f"OPTIMIZE {lab('small_files')}").collect()
    print("Rows:", spark.table(lab("small_files")).count())
    try:
        display(spark.sql(f"DESCRIBE DETAIL {lab('small_files')}").select("numFiles", "sizeInBytes"))
    except Exception as error:
        print("DESCRIBE DETAIL is not available here:", str(error)[:100])
