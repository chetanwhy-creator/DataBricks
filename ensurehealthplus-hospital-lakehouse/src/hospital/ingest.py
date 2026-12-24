"""Bronze ingestion with Databricks Auto Loader, plus the file-landing helper."""
import os
import shutil

from pyspark.sql import functions as F


def land_batch(source_root, landing_dir, batch):
    """Copies daily folders from the repo into the landing volume, as a source system would.

    batch = 'next' -> the first folder that has not landed yet
            'all'  -> every folder that has not landed yet
            a folder name such as '2025-01-03' -> exactly that folder
    """
    available = sorted(d for d in os.listdir(source_root) if os.path.isdir(os.path.join(source_root, d)))
    os.makedirs(landing_dir, exist_ok=True)
    landed = set(os.listdir(landing_dir))
    waiting = [d for d in available if d not in landed]
    if batch == "next":
        chosen = waiting[:1]
    elif batch == "all":
        chosen = waiting
    elif batch in available:
        chosen = [batch]
    else:
        raise ValueError(f"Unknown batch '{batch}'. Available: {available}")
    for day in chosen:
        target = os.path.join(landing_dir, day)
        os.makedirs(target, exist_ok=True)
        for name in sorted(os.listdir(os.path.join(source_root, day))):
            # copyfile copies content only; volumes do not support copying file permissions
            shutil.copyfile(os.path.join(source_root, day, name), os.path.join(target, name))
    return chosen


def add_audit_columns(df):
    """Lineage for every Bronze row: where it came from, when it arrived, and a unique id."""
    return df.select(
        "*",
        F.col("_metadata.file_path").alias("_source_file"),
        F.current_timestamp().alias("_ingested_at"),
        F.expr("uuid()").alias("_row_id"),
    )


def read_new_files(spark, source_dir, file_format, columns, options=None, file_filter=None):
    """Streaming DataFrame over files that Auto Loader has not seen before.

    Every column is kept as STRING so Bronze stores exactly what was received.
    Anything that does not fit the expected columns is kept in the extra column _rescued_data,
    which Auto Loader adds because of the rescuedDataColumn option.
    """
    schema = ", ".join(f"`{c}` STRING" for c in columns)
    reader = (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", file_format)
        .option("rescuedDataColumn", "_rescued_data")
        .option("recursiveFileLookup", "true")
        .schema(schema)
    )
    if file_format == "csv":
        reader = reader.option("header", "true")
    if file_filter:
        reader = reader.option("pathGlobFilter", file_filter)
    for key, value in (options or {}).items():
        reader = reader.option(key, value)
    return add_audit_columns(reader.load(source_dir))


def ingest_files(spark, source_dir, target, checkpoint, file_format, columns, options=None, file_filter=None):
    """Loads the new files into a Bronze table, then stops. The checkpoint is Auto Loader's memory."""
    query = (
        read_new_files(spark, source_dir, file_format, columns, options, file_filter)
        .writeStream.option("checkpointLocation", checkpoint)
        .trigger(availableNow=True)
        .toTable(target)
    )
    query.awaitTermination()
