-- PostgreSQL. Source tables of the asset-tracking platform.
DROP SCHEMA IF EXISTS encompass CASCADE;
CREATE SCHEMA encompass;
SET search_path = encompass;

CREATE TABLE facilities (facility_id text PRIMARY KEY, facility_name text, city text);
CREATE TABLE zones      (zone_id text PRIMARY KEY, facility_id text REFERENCES facilities, zone_name text, zone_type text);
CREATE TABLE gateways   (gateway_id text PRIMARY KEY, zone_id text REFERENCES zones, technology text, status text);
CREATE TABLE assets     (asset_id text PRIMARY KEY, asset_name text, asset_type text, facility_id text REFERENCES facilities, purchase_date date);
CREATE TABLE tags       (tag_id text PRIMARY KEY, asset_id text REFERENCES assets, technology text);
-- Events arrive from the BLE / Wi-Fi gateways as JSON documents.
CREATE TABLE device_events_raw (doc jsonb);
