-- ====================================================================
-- Citus Distributed Analytical & Metadata Verification Queries
-- ====================================================================

-- 1. Verify Active Worker Nodes
SELECT nodename, nodeport, isactive, noderole
FROM pg_dist_node
ORDER BY nodename;

-- 2. Inspect Shard Placement Across Workers
SELECT
    table_name,
    nodename,
    COUNT(*) AS shard_count
FROM citus_shards
GROUP BY table_name, nodename
ORDER BY table_name, nodename;

-- 3. Distributed Roll-Up by Year & Month (Parallel Worker Execution)
SELECT
    d.Year,
    d.Month,
    COUNT(f.IncidentID) AS TotalIncidents,
    SUM(f.ArrestCount) AS TotalArrests,
    ROUND((SUM(f.ArrestCount)::NUMERIC / NULLIF(COUNT(f.IncidentID), 0)) * 100.0, 2) AS ArrestRate
FROM citus_dw.FactCrimeIncident f
JOIN citus_dw.DimDate d ON f.DateKey = d.DateKey
GROUP BY d.Year, d.Month
ORDER BY d.Year, d.Month;

-- 4. Distributed District Aggregation (Local Reference Join on Workers)
SELECT
    l.District,
    COUNT(f.IncidentID) AS TotalIncidents,
    SUM(f.ArrestCount) AS TotalArrests,
    ROUND((SUM(f.ArrestCount)::NUMERIC / NULLIF(COUNT(f.IncidentID), 0)) * 100.0, 2) AS ArrestRate
FROM citus_dw.FactCrimeIncident f
JOIN citus_dw.DimLocation l ON f.LocationKey = l.LocationKey
GROUP BY l.District
ORDER BY TotalIncidents DESC;
