"""Health checks. Pure functions, so thresholds can be tested without a cluster."""


def pct(part, whole):
    return round(100.0 * part / whole, 2) if whole else 0.0


def evaluate(metrics, limits):
    """Returns (check, value, limit, status, what_to_do) rows. CRITICAL needs action now, WARN needs a look."""
    def row(name, value, limit, bad, level, action):
        return (name, float(value), float(limit), level if bad else "OK", action if bad else "")

    rows = [
        row("hours_since_last_load", metrics["hours_since_load"], limits["monitor_max_hours_since_load"],
            metrics["hours_since_load"] > limits["monitor_max_hours_since_load"], "CRITICAL", "Runbook 1: no new data"),
        row("rows_waiting_for_silver", metrics["rows_waiting"], 0, metrics["rows_waiting"] > 0, "CRITICAL", "Runbook 2: Silver is behind Bronze"),
        row("failed_reconciliation_checks", metrics["failed_checks"], 0, metrics["failed_checks"] > 0, "CRITICAL", "Runbook 3: reconciliation failed"),
        row("quarantine_pct", metrics["quarantine_pct"], limits["monitor_max_quarantine_pct"],
            metrics["quarantine_pct"] > limits["monitor_max_quarantine_pct"], "WARN", "Runbook 4: many bad rows"),
        row("duplicate_pct", metrics["duplicate_pct"], limits["monitor_max_duplicate_pct"],
            metrics["duplicate_pct"] > limits["monitor_max_duplicate_pct"], "WARN", "Runbook 5: a file was sent twice"),
        row("old_unmatched_reversals", metrics["old_unmatched"], 0, metrics["old_unmatched"] > 0, "WARN", "Runbook 6: reversal without claim"),
    ]
    if metrics["volume_pct"] is not None:                 # needs at least one earlier file to compare with
        rows.append(row("newest_file_volume_pct", metrics["volume_pct"], limits["monitor_min_volume_pct"],
                        metrics["volume_pct"] < limits["monitor_min_volume_pct"], "CRITICAL", "Runbook 7: file is too small"))
    return rows
