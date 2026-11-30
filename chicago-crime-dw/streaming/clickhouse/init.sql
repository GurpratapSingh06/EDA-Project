-- ====================================================================
-- ClickHouse Real-Time Data Warehouse Schema
-- Uses ReplacingMergeTree and SummingMergeTree for deduplicated
-- high-throughput event ingestion and analytical aggregations.
-- ====================================================================

CREATE DATABASE IF NOT EXISTS chicago_crime_rt;

-- 1. Raw Incident Events (Historical Replay Events)
CREATE TABLE IF NOT EXISTS chicago_crime_rt.crime_events_raw (
    incident_id UInt64,
    case_number String,
    event_timestamp DateTime64(3, 'UTC'),
    event_date Date MATERIALIZED toDate(event_timestamp),
    event_hour UInt8 MATERIALIZED toHour(event_timestamp),
    district String,
    community_area Int16,
    primary_type LowCardinality(String),
    crime_category_group LowCardinality(String),
    location_group LowCardinality(String),
    arrest_flag UInt8,
    domestic_flag UInt8,
    is_night_incident UInt8,
    replay_mode LowCardinality(String) DEFAULT 'HISTORICAL_REPLAY',
    ingested_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(ingested_at)
ORDER BY (event_timestamp, incident_id);

-- 2. District-Level Hourly Aggregates
CREATE TABLE IF NOT EXISTS chicago_crime_rt.crime_district_hourly_agg (
    event_date Date,
    event_hour UInt8,
    district LowCardinality(String),
    incident_count UInt64,
    arrest_count UInt64,
    domestic_count UInt64,
    night_count UInt64
)
ENGINE = SummingMergeTree()
ORDER BY (event_date, event_hour, district);

-- 3. 15-Minute Sliding-Window (1-Minute Slide) Aggregates from Spark
CREATE TABLE IF NOT EXISTS chicago_crime_rt.crime_window_15m_agg (
    window_start DateTime('UTC'),
    window_end DateTime('UTC'),
    district LowCardinality(String),
    crime_category_group LowCardinality(String),
    incident_count UInt64,
    arrest_count UInt64,
    domestic_count UInt64,
    updated_at DateTime64(3, 'UTC') DEFAULT now64(3)
)
ENGINE = ReplacingMergeTree(updated_at)
ORDER BY (window_start, window_end, district, crime_category_group);

-- 4. Crime Category Aggregates
CREATE TABLE IF NOT EXISTS chicago_crime_rt.crime_category_agg (
    event_date Date,
    crime_category_group LowCardinality(String),
    primary_type LowCardinality(String),
    incident_count UInt64,
    arrest_count UInt64,
    domestic_count UInt64
)
ENGINE = SummingMergeTree()
ORDER BY (event_date, crime_category_group, primary_type);

-- 5. Spark Micro-Batch Processing Telemetry
CREATE TABLE IF NOT EXISTS chicago_crime_rt.stream_processing_metrics (
    recorded_at DateTime64(3, 'UTC') DEFAULT now64(3),
    stream_name LowCardinality(String),
    batch_id UInt64,
    batch_rows UInt64,
    processing_time_ms Float64,
    ingestion_rate_eps Float64
)
ENGINE = MergeTree()
ORDER BY recorded_at;


-- ====================================================================
-- Historical Analytical Tables (497,919 Curated Records)
-- Kept strictly separate from Kafka/Spark streaming tables.
-- ====================================================================
CREATE TABLE IF NOT EXISTS chicago_crime_rt.crime_incidents_historical (
    incident_id UInt64,
    case_number String,
    event_timestamp DateTime('UTC'),
    event_date Date,
    year UInt16,
    quarter UInt8,
    month UInt8,
    event_hour UInt8,
    district LowCardinality(String),
    community_area Int16,
    primary_type LowCardinality(String),
    crime_category_group LowCardinality(String),
    location_group LowCardinality(String),
    arrest_flag UInt8,
    domestic_flag UInt8,
    is_night_incident UInt8,
    source_tag LowCardinality(String) DEFAULT 'HISTORICAL_BULK'
)
ENGINE = MergeTree()
ORDER BY (year, month, district, primary_type, incident_id);

CREATE TABLE IF NOT EXISTS chicago_crime_rt.crime_area_daily_historical (
    event_date Date,
    community_area Int16,
    total_incidents UInt64,
    total_arrests UInt64,
    total_domestic UInt64
)
ENGINE = SummingMergeTree()
ORDER BY (community_area, event_date);
