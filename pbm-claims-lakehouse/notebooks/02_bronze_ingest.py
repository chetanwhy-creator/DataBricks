# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Bronze: Auto Loader
# MAGIC Loads only new files, exactly as received (all columns as text), and adds the source file and ingestion time.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "pbm")

from pbm.config import Config
from pbm.delta_ops import write_table
from pbm import ingest
from pbm.schemas import CLAIM_COLUMNS, REFERENCE_FILES

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))

# COMMAND ----------

ingest.ingest_files(
    spark,
    source_dir=f"{cfg.landing}/claims",
    target=cfg.table("bronze", "claims_raw"),
    checkpoint=f"{cfg.checkpoints}/claims_raw",
    file_format="csv",
    columns=CLAIM_COLUMNS,
)

# COMMAND ----------

# MAGIC %md
# MAGIC Reference files are small and arrive complete, so they are simply reloaded.

# COMMAND ----------

for name in REFERENCE_FILES:
    df = spark.read.option("header", "true").csv(f"{cfg.landing}/reference/{name}.csv")
    write_table(df, cfg.table("bronze", f"ref_{name}"))

# COMMAND ----------

display(spark.sql(f"""
    SELECT _source_file, COUNT(*) AS rows_loaded, MAX(_ingested_at) AS ingested_at
    FROM {cfg.table('bronze', 'claims_raw')} GROUP BY _source_file ORDER BY _source_file
"""))
