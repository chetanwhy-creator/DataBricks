-- LEGACY JOB 2 (transform): several gateways hear one tag. Keep the strongest signal per tag and timestamp.
DROP TABLE IF EXISTS encompass.trf_location_readings;
CREATE TABLE encompass.trf_location_readings AS
SELECT event_id, tag_id, asset_id, zone_id, facility_id, zone_name, zone_type, rssi, battery_pct, event_ts
FROM (
    SELECT s.event_id, s.tag_id, t.asset_id, z.zone_id, z.facility_id, z.zone_name, z.zone_type,
           s.rssi, s.battery_pct, s.event_ts,
           ROW_NUMBER() OVER (PARTITION BY s.tag_id, s.event_ts ORDER BY s.rssi DESC, s.event_id) AS rn
    FROM encompass.stg_device_events s
    JOIN encompass.tags t     ON t.tag_id = s.tag_id
    JOIN encompass.gateways g ON g.gateway_id = s.gateway_id
    JOIN encompass.zones z    ON z.zone_id = g.zone_id
) x
WHERE rn = 1;
