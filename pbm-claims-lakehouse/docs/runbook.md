# Runbook

For whoever is on duty when `pbm-claims-daily` or `pbm-claims-monitor` fails.

**Always:** 1) read the error in the failed task, 2) find out what is affected, 3) look at the last change (Git, `ops.config_change_log`),
4) prove the cause with a query, 5) fix, 6) run again and check the reconciliation, 7) write down what prevents it next time.

A repaired run is safe. All writes are MERGEs, so processing the same rows twice changes nothing.
In Databricks, use **Repair run**: it starts again at the failed task.

| # | Alert | First look | Likely cause | Action |
|---|---|---|---|---|
| 1 | No new data | Landing volume: is today's file there? | Sender is late, or the job is paused | File missing: contact the sender. File there: run the load job |
| 2 | Silver is behind Bronze | Run history of the `silver` task | Task failed or was skipped | Read the error, fix it, repair the run |
| 3 | Reconciliation failed | `gold.reconciliation_log`, newest FAIL rows | Manual update, or a code change | Do not publish. Compare with the last good version: `DESCRIBE HISTORY`. Undo a manual update with `RESTORE` |
| 4 | Many bad rows | Count `failure_reasons` in `silver.claims_quarantine` | Format change at the sender, or a new setting | One rule fails in one file: contact the sender. Many rules: check the column order |
| 5 | A file was sent twice | `_source_file` in `silver.claim_duplicates` | The sender repeated a file | No action on the data. Tell the sender if it happens often |
| 6 | Reversal without claim | `silver.unmatched_reversals` | Claim missing, or wrong prescription number | Ask the sender for the original claim |
| 7 | File is too small | Rows per `_source_file` | Transfer stopped early, or a holiday | Ask for the file again. The rows already loaded are recognised as duplicates |

## Useful queries
```sql
-- What went wrong, newest first
SELECT * FROM workspace.pbm_ops.health_log WHERE status <> 'OK' ORDER BY checked_at DESC;

-- Which rule fails in which file
SELECT _source_file, reason, COUNT(*) FROM (SELECT _source_file, explode(failure_reasons) AS reason FROM workspace.pbm_silver.claims_quarantine) GROUP BY ALL;

-- Who changed a setting before the problem started
SELECT * FROM workspace.pbm_ops.config_change_log ORDER BY changed_at DESC;
```

## The job is slow
Open the query profile and look for the one step that takes most of the time.

| You see | Meaning | Action |
|---|---|---|
| Most files are read for a small filter | Data is not organised by that column | `OPTIMIZE ... ZORDER BY`, or liquid clustering on a new table |
| Very many small files | Many tiny writes | `OPTIMIZE`, and fewer, larger writes |
| One task runs much longer than the others | Skew: one key has most of the rows | Find it with `GROUP BY key ORDER BY COUNT(*) DESC`. Handle that key separately |
| Spill to disk | Too much data per task | Select fewer columns, filter earlier, or use larger compute |
| Large shuffle in a join with a small table | Small table is not broadcast | Broadcast hint, and up-to-date statistics |

Practise in `92_troubleshooting_lab`. Trends over time: `sql/monitoring_queries.sql`.
