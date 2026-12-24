-- LEGACY JOB 6 (reporting): share of tracked time that each asset spent in a care zone.
DROP TABLE IF EXISTS encompass.rpt_asset_utilization_daily;
CREATE TABLE encompass.rpt_asset_utilization_daily AS
SELECT v.visit_start::date AS report_date, a.asset_id, a.asset_type,
       SUM(v.dwell_minutes) AS tracked_minutes,
       SUM(CASE WHEN v.zone_type = 'CARE' THEN v.dwell_minutes ELSE 0 END) AS in_care_minutes,
       COALESCE(ROUND(100 * SUM(CASE WHEN v.zone_type = 'CARE' THEN v.dwell_minutes ELSE 0 END) / NULLIF(SUM(v.dwell_minutes), 0), 2), 0) AS utilization_pct
FROM encompass.trf_zone_visits v
JOIN encompass.assets a ON a.asset_id = v.asset_id
GROUP BY v.visit_start::date, a.asset_id, a.asset_type;
