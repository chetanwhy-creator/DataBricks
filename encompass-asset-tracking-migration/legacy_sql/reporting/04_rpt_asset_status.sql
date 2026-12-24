-- LEGACY JOB 4 (reporting): last known location and health of every asset.
-- "Now" is the newest event in the system. OFFLINE = silent for more than 4 hours. LOW_BATTERY = below 20 %.
DROP TABLE IF EXISTS encompass.rpt_asset_status;
CREATE TABLE encompass.rpt_asset_status AS
WITH last_reading AS (
    SELECT DISTINCT ON (asset_id) * FROM encompass.trf_location_readings ORDER BY asset_id, event_ts DESC
), clock AS (
    SELECT MAX(event_ts) AS now_ts FROM encompass.trf_location_readings
)
SELECT a.asset_id, a.asset_name, a.asset_type, r.zone_id, r.zone_name, r.event_ts AS last_seen_at, r.battery_pct,
       CASE WHEN r.asset_id IS NULL THEN 'NEVER_SEEN'
            WHEN c.now_ts - r.event_ts > INTERVAL '4 hours' THEN 'OFFLINE'
            WHEN r.battery_pct < 20 THEN 'LOW_BATTERY'
            ELSE 'OK' END AS asset_status
FROM encompass.assets a
LEFT JOIN last_reading r ON r.asset_id = a.asset_id
CROSS JOIN clock c;
