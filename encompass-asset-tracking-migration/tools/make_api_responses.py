"""Builds the saved API responses from the legacy status report: one correct, one with three planted defects."""
import copy
import csv
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
with open(f"{ROOT}/legacy_baseline/rpt_asset_status.csv", encoding="utf-8") as f:
    items = [{k: (float(v) if k == "battery_pct" else v) for k, v in r.items()} for r in csv.DictReader(f)]
good = {"status_code": 200, "body": {"total": len(items), "items": items}}
bad = copy.deepcopy(good)
bad["body"]["items"][2]["zone_name"] = "Storage"            # stale location
bad["body"]["items"][5]["battery_pct"] = "55%"              # wrong data type
bad["body"]["items"].pop(9)                                 # missing asset, total not updated
os.makedirs(f"{ROOT}/api_responses", exist_ok=True)
for name, doc in (("assets_status", good), ("assets_status_defect", bad)):
    with open(f"{ROOT}/api_responses/{name}.json", "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
