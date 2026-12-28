-- Job history from the Databricks system tables. New records can take about an hour to appear.
-- You need access to the schema system.lakeflow; an account admin can grant it.

-- 1. Duration and result of every run in the last 30 days
WITH latest_job AS (
  SELECT workspace_id, job_id, name FROM system.lakeflow.jobs
  QUALIFY ROW_NUMBER() OVER (PARTITION BY workspace_id, job_id ORDER BY change_time DESC) = 1
)
SELECT j.name, r.run_id, MIN(r.period_start_time) AS started_at,
       SUM(timestampdiff(SECOND, r.period_start_time, r.period_end_time)) AS seconds, MAX(r.result_state) AS result
FROM system.lakeflow.job_run_timeline r JOIN latest_job j USING (workspace_id, job_id)
WHERE r.period_start_time > current_timestamp() - INTERVAL 30 DAYS AND j.name LIKE '%pbm-claims%'
GROUP BY j.name, r.run_id
ORDER BY started_at DESC;

-- 2. Health over time: how often was each check not OK?
SELECT check_name, COUNT(*) AS runs, COUNT_IF(status <> 'OK') AS not_ok, ROUND(AVG(value), 2) AS average_value, MAX(value) AS highest_value
FROM workspace.pbm_ops.health_log
GROUP BY check_name ORDER BY not_ok DESC;
