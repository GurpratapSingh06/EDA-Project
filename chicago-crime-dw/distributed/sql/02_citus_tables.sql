-- ====================================================================
-- Citus Distributed Warehouse DDL
-- Reference Tables: Small conformed dimensions replicated to all workers.
-- Distributed Tables:
--   - citus_dw.FactCrimeIncident distributed by IncidentID (16 shards)
--   - citus_dw.FactAreaDailyPublicSafety distributed by CommunityArea (16 shards)
-- ====================================================================

DROP VIEW IF EXISTS citus_mart.PublicSafetyAnalyticsMart;
DROP TABLE IF EXISTS citus_dw.FactCrimeIncident CASCADE;
DROP TABLE IF EXISTS citus_dw.FactAreaDailyPublicSafety CASCADE;
DROP TABLE IF EXISTS citus_dw.DimDate CASCADE;
DROP TABLE IF EXISTS citus_dw.DimTime CASCADE;
DROP TABLE IF EXISTS citus_dw.DimCrimeType CASCADE;
DROP TABLE IF EXISTS citus_dw.DimLocation CASCADE;
DROP TABLE IF EXISTS citus_dw.DimIncidentContext CASCADE;

CREATE TABLE citus_dw.DimDate (
    DateKey INTEGER PRIMARY KEY,
    FullDate DATE,
    Day INTEGER,
    DayName VARCHAR(15),
    DayOfWeek INTEGER,
    Week INTEGER,
    Month INTEGER,
    MonthName VARCHAR(15),
    Quarter INTEGER,
    Year INTEGER,
    IsWeekend INTEGER
);

CREATE TABLE citus_dw.DimTime (
    TimeKey INTEGER PRIMARY KEY,
    Hour INTEGER,
    Minute INTEGER,
    TimeBand VARCHAR(20)
);

CREATE TABLE citus_dw.DimCrimeType (
    CrimeTypeKey INTEGER PRIMARY KEY,
    IUCR VARCHAR(10) NOT NULL,
    PrimaryType VARCHAR(60) NOT NULL,
    Description VARCHAR(100) NOT NULL,
    FBICode VARCHAR(10),
    CrimeCategoryGroup VARCHAR(40)
);

CREATE TABLE citus_dw.DimLocation (
    LocationKey INTEGER PRIMARY KEY,
    District VARCHAR(10) NOT NULL,
    Beat VARCHAR(10) NOT NULL,
    Ward INTEGER NOT NULL,
    CommunityArea INTEGER NOT NULL,
    LocationDescription VARCHAR(100) NOT NULL,
    LocationGroup VARCHAR(40),
    LatitudeBand VARCHAR(40),
    LongitudeBand VARCHAR(40)
);

CREATE TABLE citus_dw.DimIncidentContext (
    ContextKey INTEGER PRIMARY KEY,
    ArrestFlag INTEGER NOT NULL,
    DomesticFlag INTEGER NOT NULL,
    NightFlag INTEGER NOT NULL,
    ArrestDescription VARCHAR(20),
    DomesticDescription VARCHAR(20),
    NightDescription VARCHAR(20)
);

-- Replicate small conformed dimensions across all Citus workers as Reference Tables
-- Enables zero-shuffle local joins on every worker shard
SELECT create_reference_table('citus_dw.DimDate');
SELECT create_reference_table('citus_dw.DimTime');
SELECT create_reference_table('citus_dw.DimCrimeType');
SELECT create_reference_table('citus_dw.DimLocation');
SELECT create_reference_table('citus_dw.DimIncidentContext');

-- Distributed Fact Table: Sharded by IncidentID for uniform hash distribution (zero skew)
CREATE TABLE citus_dw.FactCrimeIncident (
    IncidentID BIGINT NOT NULL,
    CaseNumber VARCHAR(20) NOT NULL,
    DateKey INTEGER NOT NULL REFERENCES citus_dw.DimDate(DateKey),
    TimeKey INTEGER NOT NULL REFERENCES citus_dw.DimTime(TimeKey),
    CrimeTypeKey INTEGER NOT NULL REFERENCES citus_dw.DimCrimeType(CrimeTypeKey),
    LocationKey INTEGER NOT NULL REFERENCES citus_dw.DimLocation(LocationKey),
    ContextKey INTEGER NOT NULL REFERENCES citus_dw.DimIncidentContext(ContextKey),
    IncidentCount INTEGER DEFAULT 1 NOT NULL,
    ArrestCount INTEGER DEFAULT 0 NOT NULL,
    DomesticCount INTEGER DEFAULT 0 NOT NULL,
    NightCount INTEGER DEFAULT 0 NOT NULL,
    PRIMARY KEY (IncidentID)
);

SELECT create_distributed_table('citus_dw.FactCrimeIncident', 'incidentid', shard_count => 16);

-- Distributed Constellation Fact: Sharded by CommunityArea for co-located area aggregations
CREATE TABLE citus_dw.FactAreaDailyPublicSafety (
    DateKey INTEGER NOT NULL REFERENCES citus_dw.DimDate(DateKey),
    CommunityArea INTEGER NOT NULL,
    TotalIncidentCount INTEGER NOT NULL,
    TotalArrestCount INTEGER NOT NULL,
    TotalDomesticCount INTEGER NOT NULL,
    TotalNightCount INTEGER NOT NULL,
    DistinctCrimeTypes INTEGER NOT NULL,
    ArrestRate NUMERIC(5, 2) NOT NULL,
    DomesticRate NUMERIC(5, 2) NOT NULL,
    PRIMARY KEY (CommunityArea, DateKey)
);

SELECT create_distributed_table('citus_dw.FactAreaDailyPublicSafety', 'communityarea', shard_count => 16);

-- Analytical Indexes on Distributed Shards
CREATE INDEX idx_citus_fact_date ON citus_dw.FactCrimeIncident (DateKey);
CREATE INDEX idx_citus_fact_loc ON citus_dw.FactCrimeIncident (LocationKey);
CREATE INDEX idx_citus_fact_type ON citus_dw.FactCrimeIncident (CrimeTypeKey);
CREATE INDEX idx_citus_fact_time ON citus_dw.FactCrimeIncident (TimeKey);

-- Certified Distributed Analytical Mart View
CREATE OR REPLACE VIEW citus_mart.PublicSafetyAnalyticsMart AS
SELECT
    f.IncidentID,
    f.CaseNumber,
    d.FullDate AS Date,
    d.Year,
    d.Quarter,
    d.Month,
    d.MonthName,
    d.Day,
    d.DayName,
    d.DayOfWeek,
    d.IsWeekend,
    t.Hour,
    t.Minute,
    t.TimeBand,
    c.CrimeTypeKey,
    c.IUCR,
    c.PrimaryType,
    c.Description,
    c.FBICode,
    c.CrimeCategoryGroup,
    l.LocationKey,
    l.District,
    l.Beat,
    l.Ward,
    l.CommunityArea,
    l.LocationDescription,
    l.LocationGroup,
    f.ArrestCount AS ArrestFlag,
    f.DomesticCount AS DomesticFlag,
    f.NightCount AS IsNightIncident,
    f.IncidentCount
FROM citus_dw.FactCrimeIncident f
JOIN citus_dw.DimDate d ON f.DateKey = d.DateKey
JOIN citus_dw.DimTime t ON f.TimeKey = t.TimeKey
JOIN citus_dw.DimCrimeType c ON f.CrimeTypeKey = c.CrimeTypeKey
JOIN citus_dw.DimLocation l ON f.LocationKey = l.LocationKey;
