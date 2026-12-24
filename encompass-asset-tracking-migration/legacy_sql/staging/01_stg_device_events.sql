-- LEGACY JOB 1 (staging): parse, filter bad rows, remove repeated events
DROP TABLE IF EXISTS encompass.stg_device_events;
CREATE TABLE encompass.stg_device_events AS
SELECT DISTINCT ON (event_id) event_id, tag_id, gateway_id, rssi, battery_pct, event_ts
FROM (
    SELECT doc->>'event_id'                     AS event_id,
           doc->>'tag_id'                       AS tag_id,
           doc->>'gateway_id'                   AS gateway_id,
           (doc->>'rssi')::int                  AS rssi,
           (doc->>'battery_pct')::numeric(5,1)  AS battery_pct,
           CASE WHEN doc->>'event_ts' ~ '^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$'
                THEN (doc->>'event_ts')::timestamp END AS event_ts
    FROM encompass.device_events_raw
) e
WHERE event_id IS NOT NULL
  AND tag_id IS NOT NULL
  AND event_ts IS NOT NULL
  AND rssi BETWEEN -120 AND 0
  AND gateway_id IN (SELECT gateway_id FROM encompass.gateways)
ORDER BY event_id;
