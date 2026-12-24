"""Runs the real Databricks job definition on a laptop, without Databricks.

What it does
  * reads resources/*.job.yml and executes the notebooks in dependency order
  * uses pysail (a Spark Connect engine with Delta Lake support) as the Spark engine
What it replaces, because these exist only on Databricks
  * dbutils / display           -> tiny stand-ins
  * Auto Loader                 -> a batch read that remembers processed files
  * OPTIMIZE ... ZORDER, VOLUME -> skipped
  * the dlt module              -> a stand-in that applies the same expectations

Usage:  python tests/run_local.py [--runs 3] [--param batch=next] [--replay]
"""
import argparse
import glob
import json
import os
import shutil
import sys
import tempfile
import types

import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))


class NotebookExit(Exception):
    pass


def make_dbutils(params):
    widgets = types.SimpleNamespace()
    values = {}
    widgets.text = lambda name, default="", label=None: values.__setitem__(name, params.get(name, default))
    widgets.dropdown = lambda name, default, choices, label=None: values.__setitem__(name, params.get(name, default))
    widgets.get = lambda name: values[name]

    def notebook_exit(value):
        raise NotebookExit(value)

    return types.SimpleNamespace(widgets=widgets, notebook=types.SimpleNamespace(exit=notebook_exit))


class LocalSpark:
    """Passes everything to the engine except the few Databricks-only SQL commands."""

    SKIP = ("OPTIMIZE", "CREATE VOLUME", "CREATE CATALOG", "GRANT", "COMMENT ON", "ANALYZE", "SET ", "VACUUM", "ALTER TABLE")

    def __init__(self, spark):
        self._spark = spark

    def sql(self, query, *args, **kwargs):
        if query.strip().upper().startswith(self.SKIP):
            return self._spark.sql("SELECT 'skipped locally' AS note")
        if query.strip().upper().startswith("CREATE SCHEMA"):
            folder = os.path.join(os.environ["LOCAL_VOLUME_BASE"], "..", "tables", query.split(".")[-1].strip())
            query = f"{query} LOCATION '{os.path.abspath(folder)}'"
        return self._spark.sql(query, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._spark, name)


def local_read_new_files(spark, source_dir, file_format, columns, options=None, file_filter=None, skip=()):
    """Batch version of Auto Loader: reads every matching file that is not in skip."""
    from functools import reduce

    from pyspark.sql import functions as F

    found = sorted(glob.glob(os.path.join(source_dir, "**", file_filter or "*"), recursive=True))
    files = [f for f in found if os.path.isfile(f) and f not in skip]
    schema = ", ".join(f"`{c}` STRING" for c in columns)
    frames = []
    for path in files:
        if file_format == "csv":
            df = spark.read.schema(schema).options(**(options or {})).option("header", "true").csv(path)
        else:                                  # nested JSON stays JSON text, as Auto Loader does for STRING columns
            text = lambda v: v if v is None or isinstance(v, str) else json.dumps(v)
            with open(path, encoding="utf-8") as f:
                rows = [tuple(text(json.loads(line).get(c)) for c in columns) for line in f if line.strip()]
            df = spark.createDataFrame(rows, schema)
        frames.append(df.select("*", F.lit(None).cast("string").alias("_rescued_data"), F.lit(path).alias("_source_file"),
                                F.current_timestamp().alias("_ingested_at"), F.expr("uuid()").alias("_row_id")))
    return files, reduce(lambda a, b: a.unionByName(b), frames) if frames else None


def local_ingest_files(spark, source_dir, target, checkpoint, file_format, columns, options=None, file_filter=None):
    os.makedirs(checkpoint, exist_ok=True)
    state = os.path.join(checkpoint, "files.json")
    seen = set(json.load(open(state))) if os.path.exists(state) else set()
    files, df = local_read_new_files(spark, source_dir, file_format, columns, options, file_filter, seen)
    if df is not None:
        df.write.format("delta").mode("append").saveAsTable(target)
    json.dump(sorted(seen | set(files)), open(state, "w"))


def start_engine():
    from pysail.spark import SparkConnectServer
    from pyspark.sql import SparkSession

    server = SparkConnectServer("127.0.0.1", 0)
    server.start(background=True)
    _, port = server.listening_address
    return server, LocalSpark(SparkSession.builder.remote(f"sc://127.0.0.1:{port}").getOrCreate())


def run_notebook(path, spark, params, quiet=False):
    print(f"\n--- {os.path.relpath(path, ROOT)}")
    previous = os.getcwd()
    os.chdir(os.path.dirname(path))
    show = (lambda *a, **k: None) if quiet else (lambda df, *a, **k: df.show(15, truncate=False) if hasattr(df, "show") else print(df))
    scope = {"__name__": "__main__", "spark": spark, "dbutils": make_dbutils(params), "display": show}
    try:
        exec(compile(open(path, encoding="utf-8").read(), path, "exec"), scope)
    except NotebookExit as done:
        print("notebook exit:", done)
    finally:
        os.chdir(previous)


def job_tasks():
    """Tasks of the job file, sorted so that every task comes after its dependencies."""
    path = sorted(glob.glob(os.path.join(ROOT, "resources", "*.job.yml")))[0]
    job = next(iter(yaml.safe_load(open(path, encoding="utf-8"))["resources"]["jobs"].values()))
    pending, ordered, done = list(job["tasks"]), [], set()
    while pending:
        ready = [t for t in pending if all(d["task_key"] in done for d in t.get("depends_on", []))]
        if not ready:
            raise ValueError("Circular or missing depends_on in the job file")
        for task in ready:
            ordered.append(task)
            done.add(task["task_key"])
            pending.remove(task)
    return ordered


def run_job(spark, params, quiet=True):
    for task in job_tasks():
        if "notebook_task" in task:
            path = os.path.normpath(os.path.join(ROOT, "resources", task["notebook_task"]["notebook_path"]))
            task_params = {k: v for k, v in task["notebook_task"].get("base_parameters", {}).items() if "{{" not in str(v)}
            run_notebook(path, spark, {**task_params, **params}, quiet)
        elif "pipeline_task" in task:
            from local_dlt import run_pipeline

            run_pipeline(ROOT, spark, params)


def new_workspace(prefix):
    """Fresh temporary folder that plays the role of the Databricks workspace."""
    folder = tempfile.mkdtemp(prefix="lakehouse_")
    os.environ["LOCAL_VOLUME_BASE"] = os.path.join(folder, "Volumes")
    os.chdir(folder)
    server, spark = start_engine()
    spark.sql("SET spark.sql.ansi.enabled = true")
    import importlib

    package = next(d for d in os.listdir(os.path.join(ROOT, "src")) if os.path.isdir(os.path.join(ROOT, "src", d)) and not d.startswith("_"))
    module = importlib.import_module(f"{package}.ingest")
    module.ingest_files = local_ingest_files
    module.read_new_files = lambda *a, **k: local_read_new_files(*a, **k)[1]
    params = {"catalog": "sail", "schema_prefix": prefix}
    return folder, server, spark, params


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--param", action="append", default=[])
    parser.add_argument("--show", action="store_true", help="print the tables that notebooks display")
    parser.add_argument("--replay", action="store_true", help="forget the watermarks and run again; checks must still pass")
    parser.add_argument("--after", action="append", default=[], help="extra notebook to run at the end")
    args = parser.parse_args()
    start_dir = os.getcwd()
    folder, server, spark, params = new_workspace("local")
    params.update(p.split("=", 1) for p in args.param)
    try:
        run_notebook(os.path.join(ROOT, "notebooks", "00_setup.py"), spark, params, not args.show)
        for n in range(args.runs):
            print(f"\n================ JOB RUN {n + 1} ================")
            run_job(spark, params, not args.show)
        if args.replay:
            print("\n================ REPLAY: watermarks lost, everything is processed again ================")
            if spark.catalog.tableExists("sail.local_silver.pipeline_watermarks"):
                spark.sql("DELETE FROM sail.local_silver.pipeline_watermarks").collect()
            run_job(spark, params, not args.show)
        for extra in args.after:
            run_notebook(os.path.join(ROOT, "notebooks", extra), spark, params, not args.show)
        print("\nLOCAL RUN FINISHED OK")
    finally:
        os.chdir(start_dir)
        shutil.rmtree(folder, ignore_errors=True)
