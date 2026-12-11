-- =============================================================================
-- 02_load.sql : Load Instructions & Post-Load Verification Checks (Oracle SQL)
-- Student     : Kamlesh Kumar (Roll No: 2500320100602)
--
-- HOW DATA IS LOADED:
--   Option A (Recommended): Run `python python/load_to_oracle.py`
--     Uses `oracledb` batch `executemany()` to load all cleaned CSVs from
--     `data/cleaned/` into Oracle in parent-to-child order:
--       1. DIM_SEASON  (12 rows)
--       2. DIM_TEAM    (13 rows)
--       3. DIM_VENUE   (33 rows)
--       4. DIM_PLAYER  (512 rows)
--       5. DIM_MATCH   (756 rows)
--       6. FACT_DELIVERIES      (150,460 rows)
--       7. FACT_BATTING_INNINGS (9,550 rows)
--       8. FACT_BOWLING_INNINGS (7,571 rows)
--
--   Option B (SQL Developer / SQL*Loader):
--     Import the CSVs from `data/cleaned/` using the same load order above so
--     that Foreign Key constraints remain satisfied.
-- =============================================================================

-- Post-load row count reconciliation query (expected counts noted in comments)
SELECT 'DIM_SEASON'           AS table_name, COUNT(*) AS row_count FROM DIM_SEASON
UNION ALL
SELECT 'DIM_TEAM'             AS table_name, COUNT(*) AS row_count FROM DIM_TEAM
UNION ALL
SELECT 'DIM_VENUE'            AS table_name, COUNT(*) AS row_count FROM DIM_VENUE
UNION ALL
SELECT 'DIM_PLAYER'           AS table_name, COUNT(*) AS row_count FROM DIM_PLAYER
UNION ALL
SELECT 'DIM_MATCH'            AS table_name, COUNT(*) AS row_count FROM DIM_MATCH
UNION ALL
SELECT 'FACT_DELIVERIES'      AS table_name, COUNT(*) AS row_count FROM FACT_DELIVERIES
UNION ALL
SELECT 'FACT_BATTING_INNINGS' AS table_name, COUNT(*) AS row_count FROM FACT_BATTING_INNINGS
UNION ALL
SELECT 'FACT_BOWLING_INNINGS' AS table_name, COUNT(*) AS row_count FROM FACT_BOWLING_INNINGS;

-- Check ball-data coverage flag matches FACT_DELIVERIES presence
SELECT
    m.season,
    COUNT(*) AS total_matches,
    SUM(CASE WHEN m.has_ball_data = 1 THEN 1 ELSE 0 END) AS with_ball_data,
    SUM(CASE WHEN m.has_ball_data = 0 THEN 1 ELSE 0 END) AS missing_ball_data
FROM DIM_MATCH m
GROUP BY m.season
ORDER BY m.season;

-- Verify super overs are flagged and preserved (expected: 81 rows)
SELECT is_super_over, COUNT(*) AS ball_count
FROM FACT_DELIVERIES
GROUP BY is_super_over;
