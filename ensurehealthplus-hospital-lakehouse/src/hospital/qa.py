"""Data-driven test execution with a defect life cycle.

  test fails for the first time  -> a defect is opened          (status OPEN)
  test still fails on the retest -> the same defect stays open  (runs_failed goes up)
  test passes again              -> the defect is closed        (status CLOSED)
  test fails after a close       -> the defect is reopened      (status REOPENED)
"""
import csv


def load_test_cases(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_test_case(run_sql, case, names):
    """run_sql: function that takes SQL and returns the first value. Returns (actual, status)."""
    try:
        actual = run_sql(case["sql"].format(**names))
        status = "PASS" if float(actual or 0) == float(case["expected"]) else "FAIL"
        return str(actual), status
    except Exception as error:                       # a test that cannot run is not a passed test
        return str(error).splitlines()[0][:300], "BLOCKED"


def next_defect_state(current, passed, run_no):
    """current: dict with status, opened_run, closed_run, runs_failed - or None. Returns the new dict or None."""
    if passed:
        if current is None or current["status"] == "CLOSED":
            return current
        return {**current, "status": "CLOSED", "closed_run": run_no}
    if current is None:
        return {"status": "OPEN", "opened_run": run_no, "closed_run": None, "runs_failed": 1}
    status = "REOPENED" if current["status"] == "CLOSED" else current["status"]
    return {**current, "status": status, "closed_run": None, "runs_failed": current["runs_failed"] + 1}
