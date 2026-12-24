# Databricks notebook source
# MAGIC %md
# MAGIC # 90 - Performance tuning lab
# MAGIC Not part of the job. Shows each tuning technique on a bigger generated table, with the evidence for its effect.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "encompass")
dbutils.widgets.text("rows", "5000000")

import time

from pyspark.sql import functions as F

from encompass.config import Config

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
ROWS = int(dbutils.widgets.get("rows"))
PLAIN, TUNED = cfg.table("validation", "perf_events_plain"), cfg.table("validation", "perf_events_tuned")


def timed(label, query):
    start = time.time()
    result = spark.sql(query).collect()
    print(f"{label:<28} {time.time() - start:6.2f} s   {result[0]}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Partitioning and Z-ordering
# MAGIC * **Partitioning** splits the table into one folder per day. A filter on the day skips whole folders.
# MAGIC * **Z-ordering** sorts data inside the files, so Delta's min/max statistics can skip files for a `tag_id`.
# MAGIC
# MAGIC This is a lab table. In practice Databricks advises against partitioning tables under about 1 TB, and recommends
# MAGIC *liquid clustering* (`CLUSTER BY`) for new tables.

# COMMAND ----------

events = spark.range(ROWS).select(
    F.concat(F.lit("TAG"), F.lpad((F.hash("id") % 5000 + 5000).cast("string"), 5, "0")).alias("tag_id"),
    F.concat(F.lit("F0"), (F.col("id") % 2 + 1).cast("string"), F.lit("-Z0"), (F.col("id") % 7 + 1).cast("string")).alias("zone_id"),
    (F.lit(-40) - F.col("id") % 50).cast("int").alias("rssi"),
    F.expr("date_add(DATE'2025-03-01', CAST(id % 30 AS INT))").alias("event_date"),
)
events.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(PLAIN)
events.write.format("delta").mode("overwrite").option("overwriteSchema", "true").partitionBy("event_date").saveAsTable(TUNED)
display(spark.sql(f"OPTIMIZE {TUNED} ZORDER BY (tag_id)"))

# COMMAND ----------

where = "WHERE event_date = DATE'2025-03-10' AND tag_id = 'TAG05000'"
timed("plain table", f"SELECT COUNT(*) AS readings, AVG(rssi) AS avg_rssi FROM {PLAIN} {where}")
timed("partitioned + z-ordered", f"SELECT COUNT(*) AS readings, AVG(rssi) AS avg_rssi FROM {TUNED} {where}")

# Open "See performance" under the cell and compare "Files read" and "Files pruned" of both queries.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Predicate pushdown
# MAGIC The filter is sent down to the file reader. In the plan look for `PartitionFilters`, `PushedFilters` or `RequiredDataFilters`.
# MAGIC Wrapping the column in a function prevents skipping, so write `event_date = DATE'...'`, not `date_format(event_date, ...) = '...'`.

# COMMAND ----------

spark.sql(f"SELECT COUNT(*) FROM {TUNED} {where}").explain()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Broadcast join
# MAGIC The zone table has 14 rows. Sending it to every worker avoids shuffling millions of events.
# MAGIC The first plan contains `BroadcastHashJoin`. The second forces a `SortMergeJoin` for comparison.

# COMMAND ----------

ZONES = cfg.table("lakehouse", "bronze_zones")
timed("broadcast join", f"SELECT /*+ BROADCAST(z) */ COUNT(*) AS n FROM {PLAIN} e JOIN {ZONES} z ON z.zone_id = e.zone_id")
timed("sort-merge join", f"SELECT /*+ MERGE(z) */ COUNT(*) AS n FROM {PLAIN} e JOIN {ZONES} z ON z.zone_id = e.zone_id")
spark.sql(f"SELECT /*+ BROADCAST(z) */ z.zone_name, COUNT(*) FROM {PLAIN} e JOIN {ZONES} z ON z.zone_id = e.zone_id GROUP BY z.zone_name").explain()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Adaptive Query Execution (AQE)
# MAGIC AQE changes the plan while the query runs: it merges small shuffle partitions, splits skewed ones, and switches to a broadcast
# MAGIC join when a side turns out to be small. It is on by default. Serverless compute manages it and does not let you change it,
# MAGIC so the cell only reports the setting. On a classic cluster you can switch it off and compare.

# COMMAND ----------

for setting in ("spark.sql.adaptive.enabled", "spark.sql.adaptive.coalescePartitions.enabled", "spark.sql.adaptive.skewJoin.enabled"):
    try:
        print(f"{setting} = {spark.conf.get(setting)}")
    except Exception:
        print(f"{setting}: managed by serverless compute")

# COMMAND ----------

# Clean up the lab tables
spark.sql(f"DROP TABLE IF EXISTS {PLAIN}")
spark.sql(f"DROP TABLE IF EXISTS {TUNED}")
