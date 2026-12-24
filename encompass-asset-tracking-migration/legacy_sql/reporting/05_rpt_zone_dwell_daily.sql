-- LEGACY JOB 5 (reporting): visits and dwell time per zone and day.
-- Known behaviour: a visit that crosses midnight is counted fully on the day it started.
DROP TABLE IF EXISTS encompass.rpt_zone_dwell_daily;
CREATE TABLE encompass.rpt_zone_dwell_daily AS
SELECT v.visit_start::date AS report_date, v.facility_id, f.facility_name, v.zone_id, v.zone_name,
       COUNT(*)::int AS visits, COUNT(DISTINCT v.asset_id)::int AS distinct_assets,
       SUM(v.dwell_minutes) AS total_dwell_minutes, ROUND(AVG(v.dwell_minutes), 2) AS avg_dwell_minutes
FROM encompass.trf_zone_visits v
JOIN encompass.facilities f ON f.facility_id = v.facility_id
GROUP BY v.visit_start::date, v.facility_id, f.facility_name, v.zone_id, v.zone_name;
