"""Checks a REST API response against the contract (api/openapi.yaml) and against the database."""

REQUIRED = {"asset_id": str, "asset_name": str, "zone_id": str, "zone_name": str, "last_seen_at": str, "battery_pct": (int, float), "asset_status": str}
ALLOWED_STATUS = {"OK", "OFFLINE", "LOW_BATTERY", "NEVER_SEEN"}


def check_response(response, database_rows):
    """response: {"status_code": 200, "body": {"total": n, "items": [...]}}
    database_rows: {asset_id: {column: value}}   Returns (check, asset_id, expected, actual, ok) rows."""
    results = [("status_code", None, "200", str(response["status_code"]), response["status_code"] == 200)]
    if response["status_code"] != 200:
        return results
    items = response["body"]["items"]
    results.append(("total_matches_items", None, str(len(items)), str(response["body"]["total"]), response["body"]["total"] == len(items)))
    results.append(("record_count_matches_database", None, str(len(database_rows)), str(len(items)), len(items) == len(database_rows)))
    for item in items:
        key = item.get("asset_id")
        for field, kind in REQUIRED.items():
            if not isinstance(item.get(field), kind):
                results.append(("schema:" + field, key, "present, correct type", repr(item.get(field)), False))
        if item.get("asset_status") not in ALLOWED_STATUS:
            results.append(("allowed_status", key, "one of " + ", ".join(sorted(ALLOWED_STATUS)), str(item.get("asset_status")), False))
        row = database_rows.get(key)
        if row is None:
            results.append(("asset_in_database", key, "exists", "not found", False))
            continue
        for field, kind in REQUIRED.items():
            if not isinstance(item.get(field), kind):
                continue                                          # already reported as a schema failure
            expected, actual = str(row[field]), str(item[field])
            if field == "battery_pct":
                expected, actual = f"{float(row[field]):.1f}", f"{float(item[field]):.1f}"
            results.append(("value:" + field, key, expected, actual, expected == actual))
    return results
