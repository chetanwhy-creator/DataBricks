#!/usr/bin/env bash
# Runs the legacy PostgreSQL jobs and exports their results to data/legacy_baseline.
# Needs psql and a database.  Example with Docker:
#   docker run -d --name encompass-pg -e POSTGRES_HOST_AUTH_METHOD=trust -p 5432:5432 postgres:16
#   PGHOST=localhost PGUSER=postgres bash tools/run_legacy.sh
set -euo pipefail
cd "$(dirname "$0")/.."
P="psql -q -v ON_ERROR_STOP=1"
$P -f legacy_sql/ddl/create_tables.sql
for t in facilities zones gateways assets tags; do
  $P -c "\copy encompass.$t FROM 'data/raw/master/$t.csv' CSV HEADER"
done
for f in data/raw/events/*/device_events.json; do
  $P -c "\copy encompass.device_events_raw (doc) FROM '$f'"
done
for f in legacy_sql/{staging,transform,reporting}/*.sql; do echo "running $f"; $P -f "$f"; done

OUT=data/legacy_baseline; mkdir -p $OUT
export_table() { $P -c "\copy (SELECT * FROM encompass.$1 ORDER BY $2) TO '$OUT/$1.csv' CSV HEADER"; }
export_table trf_zone_visits "asset_id, visit_no"
export_table rpt_asset_status "asset_id"
export_table rpt_zone_dwell_daily "report_date, zone_id"
export_table rpt_asset_utilization_daily "report_date, asset_id"
$P -c "\copy (SELECT table_name, column_name, ordinal_position, data_type FROM information_schema.columns WHERE table_schema = 'encompass' AND (table_name LIKE 'rpt%' OR table_name = 'trf_zone_visits') ORDER BY 1, 3) TO '$OUT/_schema.csv' CSV HEADER"
$P -At -c "SELECT 'stg_device_events', COUNT(*) FROM encompass.stg_device_events UNION ALL SELECT 'trf_location_readings', COUNT(*) FROM encompass.trf_location_readings"
wc -l $OUT/*.csv
