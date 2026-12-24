"""Minimal stand-in for the dlt module, so the pipeline file can be executed without Databricks."""
import glob
import os
import sys
import types

import yaml


def run_pipeline(root, spark, params):
    path = sorted(glob.glob(os.path.join(root, "resources", "*.pipeline.yml")))[0]
    pipeline = next(iter(yaml.safe_load(open(path, encoding="utf-8"))["resources"]["pipelines"].values()))
    schema = f"{params['catalog']}.{params['schema_prefix']}_lakehouse"
    landing = f"{os.environ['LOCAL_VOLUME_BASE']}/{params['catalog']}/{params['schema_prefix']}_bronze/landing"
    tables, built = {}, set()

    def expectation(rules, action):
        def decorate(fn):
            fn.rules = [(n, c, action) for n, c in rules.items()] + getattr(fn, "rules", [])
            return fn
        return decorate

    def table(name=None, **_):
        def decorate(fn):
            tables[name or fn.__name__] = fn
            return fn
        return decorate

    def build(name):
        if name in built:
            return
        fn = tables[name]
        df = fn()
        for rule, condition, action in getattr(fn, "rules", []):
            failed = df.where(f"NOT coalesce({condition}, false)").count()
            if failed:
                print(f"    expectation {rule:<20} {failed:>5} rows failed -> {action}")
            if failed and action == "fail":
                raise RuntimeError(f"Expectation {rule} failed in {name}")
        dropping = [c for _, c, action in getattr(fn, "rules", []) if action == "drop"]
        if dropping:
            df = df.where(" AND ".join(f"coalesce({c}, false)" for c in dropping))
        df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{schema}.{name}")
        built.add(name)
        print(f"  {name:<32}{spark.table(f'{schema}.{name}').count():>7} rows")

    def read(name):
        build(name)
        return spark.table(f"{schema}.{name}")

    fake = types.ModuleType("dlt")
    fake.table, fake.read, fake.read_stream = table, read, read
    fake.expect = lambda n, c: expectation({n: c}, "keep")
    fake.expect_or_fail = lambda n, c: expectation({n: c}, "fail")
    fake.expect_all_or_drop = lambda rules: expectation(rules, "drop")
    sys.modules["dlt"] = fake
    conf = {"encompass.source_path": os.path.join(root, "src"), "encompass.landing_path": landing}
    scoped = types.SimpleNamespace(conf=types.SimpleNamespace(get=conf.__getitem__), read=spark.read, sql=spark.sql, createDataFrame=spark.createDataFrame)
    for library in pipeline["libraries"]:
        source = os.path.normpath(os.path.join(root, "resources", library["notebook"]["path"]))
        print("\n--- pipeline", os.path.relpath(source, root))
        exec(compile(open(source, encoding="utf-8").read(), source, "exec"), {"spark": scoped, "__name__": "pipeline"})
    for name in list(tables):
        build(name)
