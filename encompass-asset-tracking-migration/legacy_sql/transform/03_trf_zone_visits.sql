-- LEGACY JOB 3 (transform): turn single readings into visits.
-- A new visit starts when the zone changes or when the tag was not heard for more than 60 minutes.
DROP TABLE IF EXISTS encompass.trf_zone_visits;
CREATE TABLE encompass.trf_zone_visits AS
WITH ordered AS (
    SELECT *, LAG(zone_id)  OVER (PARTITION BY asset_id ORDER BY event_ts) AS prev_zone,
              LAG(event_ts) OVER (PARTITION BY asset_id ORDER BY event_ts) AS prev_ts
    FROM encompass.trf_location_readings
), flagged AS (
    SELECT *, CASE WHEN prev_zone IS DISTINCT FROM zone_id OR event_ts - prev_ts > INTERVAL '60 minutes' THEN 1 ELSE 0 END AS is_new
    FROM ordered
), numbered AS (
    SELECT *, SUM(is_new) OVER (PARTITION BY asset_id ORDER BY event_ts) AS visit_no FROM flagged
)
SELECT asset_id, visit_no::int AS visit_no, zone_id, facility_id, zone_name, zone_type,
       MIN(event_ts) AS visit_start, MAX(event_ts) AS visit_end, COUNT(*)::int AS readings,
       ROUND(EXTRACT(EPOCH FROM MAX(event_ts) - MIN(event_ts))::numeric / 60, 2) AS dwell_minutes
FROM numbered
GROUP BY asset_id, visit_no, zone_id, facility_id, zone_name, zone_type;
