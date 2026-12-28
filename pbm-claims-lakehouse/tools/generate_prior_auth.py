"""Creates data/api/prior_authorizations.json: what the (mock) prior-authorization system knows.
It is derived from the claims that were rejected with code 75. Run after generate_data.py."""
import csv
import glob
import json
import os
import random
from datetime import datetime, timedelta

random.seed(75)
ROOT = os.path.join(os.path.dirname(__file__), "..", "data")
pairs = {}
for path in sorted(glob.glob(f"{ROOT}/raw/claims/*/claims_????????.csv")):
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["transaction_status"] == "R" and r["reject_code"] == "75":
                key = (r["cardholder_id"], r["product_service_id"])
                pairs[key] = min(pairs.get(key, r["submitted_at"]), r["submitted_at"])

records = []
for (member, ndc), rejected_at in sorted(pairs.items(), key=lambda x: (x[1], x[0])):
    if random.random() < .25:                       # nobody asked for an authorization
        continue
    requested = datetime.fromisoformat(rejected_at) + timedelta(hours=random.randint(1, 30))
    status = random.choices(["APPROVED", "DENIED", "PENDING"], [60, 20, 20])[0]
    decided = requested + timedelta(hours=random.randint(4, 72)) if status != "PENDING" else None
    records.append({
        "pa_number": f"PA{len(records) + 1:06d}", "member_id": member, "ndc": ndc, "status": status,
        "requested_at": str(requested), "decided_at": str(decided) if decided else None,
        "valid_to": str((decided + timedelta(days=365)).date()) if status == "APPROVED" else None,
        "updated_at": str(decided or requested),
    })
os.makedirs(f"{ROOT}/api", exist_ok=True)
with open(f"{ROOT}/api/prior_authorizations.json", "w", encoding="utf-8") as f:
    json.dump(records, f, indent=0)
print(len(pairs), "member/drug pairs rejected with 75,", len(records), "authorization requests")
