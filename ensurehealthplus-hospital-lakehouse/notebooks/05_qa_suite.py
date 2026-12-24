# Databricks notebook source
# MAGIC %md
# MAGIC # 05 - QA suite: execute, report, retest
# MAGIC Runs every test case in qa/test_cases.csv, stores the result, and opens, keeps or closes defects. A failed Critical test fails the job.

# COMMAND ----------

import os
import sys

sys.path.append(os.path.abspath("../src"))

dbutils.widgets.text("catalog", "workspace")
dbutils.widgets.text("schema_prefix", "hospital")

from pyspark.sql import functions as F

from hospital.config import Config
from hospital.delta_ops import merge_upsert, write_table
from hospital.qa import load_test_cases, next_defect_state, run_test_case

cfg = Config(dbutils.widgets.get("catalog"), dbutils.widgets.get("schema_prefix"))
RESULTS, DEFECTS = cfg.table("qa", "test_results"), cfg.table("qa", "defects")
names = dict(silver=cfg.schema("silver"), gold=cfg.schema("gold"))

# COMMAND ----------

cases = load_test_cases(os.path.abspath("../qa/test_cases.csv"))
has_history = spark.catalog.tableExists(RESULTS)
run_no = (spark.table(RESULTS).agg(F.max("run_no")).first()[0] if has_history else 0) + 1
defects = {r.test_case_id: r.asDict() for r in spark.table(DEFECTS).collect()} if spark.catalog.tableExists(DEFECTS) else {}

results, changed = [], []
for case in cases:
    actual, status = run_test_case(lambda q: spark.sql(q).first()[0], case, names)
    results.append((run_no, case["test_case_id"], case["module"], case["title"], case["severity"], case["test_type"], case["expected"], actual, status))
    print(f"{status:7} {case['test_case_id']}  {case['title']}" + ("" if status == "PASS" else f"   expected {case['expected']}, actual {actual}"))
    before = defects.get(case["test_case_id"])
    after = next_defect_state(before, status == "PASS", run_no)
    if after != before:
        changed.append((f"DEF-{case['test_case_id'][3:]}", case["test_case_id"], case["module"], case["title"], case["severity"], after["status"], after["opened_run"], after["closed_run"], after["runs_failed"]))

# COMMAND ----------

write_table(spark.createDataFrame(results, "run_no int, test_case_id string, module string, title string, severity string, test_type string, expected string, actual string, status string")
            .withColumn("executed_at", F.current_timestamp()), RESULTS, mode="append")
defect_schema = "defect_id string, test_case_id string, module string, title string, severity string, status string, opened_run int, closed_run int, runs_failed int"
merge_upsert(spark, spark.createDataFrame(changed, defect_schema).withColumn("updated_at", F.current_timestamp()), DEFECTS, ["defect_id"])

# COMMAND ----------

display(spark.sql(f"SELECT module, COUNT_IF(status = 'PASS') AS passed, COUNT_IF(status <> 'PASS') AS not_passed FROM {RESULTS} WHERE run_no = {run_no} GROUP BY module ORDER BY module"))

# COMMAND ----------

display(spark.sql(f"SELECT defect_id, title, severity, status, opened_run, closed_run, runs_failed FROM {DEFECTS} ORDER BY defect_id"))

# COMMAND ----------

blockers = [r for r in results if r[-1] != "PASS" and (r[4] == "Critical" or r[-1] == "BLOCKED")]
if blockers:
    raise Exception("Critical or blocked test cases: " + ", ".join(r[1] for r in blockers))
print(f"Run {run_no}: {sum(r[-1] == 'PASS' for r in results)} of {len(results)} passed, no critical failure")
