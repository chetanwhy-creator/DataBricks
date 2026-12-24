"""Proves that the lakehouse tables equal the legacy tables.

Four levels, from cheap to exact:
  1. schema     same column names and compatible types
  2. row count
  3. aggregates sum of every numeric column
  4. checksum   one number per column, built from every key + value
If a checksum differs, row_differences() shows exactly which rows and columns are wrong.
"""
from pyspark.sql import functions as F

# PostgreSQL type -> Spark types that hold the same values
TYPE_MAP = {
    "text": {"string"}, "integer": {"int", "bigint"}, "bigint": {"bigint"}, "date": {"date"},
    "timestamp without time zone": {"timestamp", "timestamp_ntz"}, "numeric": {"decimal"},
}
SPARK_TYPE = {"text": "string", "integer": "int", "bigint": "bigint", "date": "date", "timestamp without time zone": "timestamp", "numeric": "decimal(18,2)"}

# legacy table -> (lakehouse table, business key)
TABLE_PAIRS = {
    "trf_zone_visits": ("silver_zone_visits", ["asset_id", "visit_no"]),
    "rpt_asset_status": ("gold_asset_status", ["asset_id"]),
    "rpt_zone_dwell_daily": ("gold_zone_dwell_daily", ["report_date", "zone_id"]),
    "rpt_asset_utilization_daily": ("gold_asset_utilization_daily", ["report_date", "asset_id"]),
}


def normalize(df):
    """Same text for the same value on both sides: 74.5 and 74.50 must not count as a difference."""
    out = []
    for name, dtype in df.dtypes:
        col = F.col(name)
        if dtype.startswith("decimal") or dtype in ("double", "float"):
            col = col.cast("decimal(18,2)").cast("string")
        elif dtype.startswith("timestamp"):
            col = F.date_format(col, "yyyy-MM-dd HH:mm:ss")
        else:
            col = col.cast("string")
        out.append(F.coalesce(col, F.lit("<null>")).alias(name))
    return df.select(*out)


def schema_check(table, legacy_columns, new_df):
    """legacy_columns: list of (column_name, postgres_type). Returns (level, item, legacy, lakehouse, ok) rows."""
    new = dict(new_df.dtypes)
    rows = []
    for name, pg_type in legacy_columns:
        actual = new.get(name, "missing")
        ok = actual.split("(")[0] in TYPE_MAP.get(pg_type, set())
        rows.append((table, "schema", name, pg_type, actual, ok))
    for name in set(new) - {c for c, _ in legacy_columns}:
        rows.append((table, "schema", name, "missing", new[name], False))
    return rows


def _profile(df, keys):
    """One row with the row count, the sum of each numeric column and a checksum of each column."""
    numeric = [c for c, t in df.dtypes if t.split("(")[0] in ("int", "bigint", "decimal", "double")]
    sums = df.agg(F.count("*").alias("row_count"), *[F.sum(F.col(c).cast("decimal(28,2)")).alias(f"sum__{c}") for c in numeric]).first().asDict()
    text = normalize(df)
    # The key is part of the hash, so two rows that swap their values are detected as well.
    hashes = text.agg(*[F.sum(F.crc32(F.concat_ws("|", *keys, F.col(c)))).alias(f"crc__{c}") for c in text.columns]).first().asDict()
    return {**sums, **hashes}


def compare(table, legacy_df, new_df, keys):
    new_df = new_df.select(*legacy_df.columns)
    old, new = _profile(legacy_df, keys), _profile(new_df, keys)
    labels = {"row_count": "row_count", "sum": "aggregate_sum", "crc": "column_checksum"}
    rows = []
    for item in old:
        level = labels[item.split("__")[0]]
        rows.append((table, level, item.split("__")[-1], str(old[item]), str(new.get(item)), old[item] == new.get(item)))
    return rows


def row_differences(legacy_df, new_df, keys):
    """Every differing cell: key, column, legacy value, lakehouse value."""
    old, new = normalize(legacy_df), normalize(new_df.select(*legacy_df.columns))
    others = [c for c in legacy_df.columns if c not in keys]
    o = old.select(F.concat_ws("|", *keys).alias("row_key"), F.array(*others).alias("o"))
    n = new.select(F.concat_ws("|", *keys).alias("row_key"), F.array(*others).alias("n"))
    joined = o.join(n, "row_key", "full")
    parts = [
        joined.where(~F.col("o")[i].eqNullSafe(F.col("n")[i])).select("row_key", F.lit(c).alias("column_name"), F.col("o")[i].alias("legacy_value"), F.col("n")[i].alias("lakehouse_value"))
        for i, c in enumerate(others)
    ]
    result = parts[0]
    for p in parts[1:]:
        result = result.unionByName(p)
    return result
