-- =============================================================================
-- 04_views.sql : Reusable Oracle SQL Views for Reporting & Power BI
-- Student      : Kamlesh Kumar (Roll No: 2500320100602)
-- Views        : vw_batting_summary, vw_bowling_summary,
--                vw_season_top_batters, vw_season_top_bowlers,
--                vw_player_comparison
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. VW_BATTING_SUMMARY : Career batting KPIs (2008-2017 regular innings)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_batting_summary AS
SELECT
    p.player_id,
    p.player_name,
    COUNT(DISTINCT f.match_id) AS matches_batted,
    COUNT(*) AS innings,
    SUM(f.is_not_out) AS not_outs,
    SUM(f.is_dismissed) AS dismissals,
    SUM(f.runs) AS runs,
    SUM(f.balls_faced) AS balls_faced,
    MAX(f.runs) AS hs_runs,
    ROUND(SUM(f.runs) * 1.0 / NULLIF(SUM(f.is_dismissed), 0), 2) AS batting_avg,
    ROUND(SUM(f.runs) * 100.0 / NULLIF(SUM(f.balls_faced), 0), 2) AS strike_rate,
    SUM(CASE WHEN f.runs >= 100 THEN 1 ELSE 0 END) AS hundreds,
    SUM(CASE WHEN f.runs BETWEEN 50 AND 99 THEN 1 ELSE 0 END) AS fifties,
    SUM(f.fours) AS fours,
    SUM(f.sixes) AS sixes
FROM FACT_BATTING_INNINGS f
JOIN DIM_PLAYER p ON f.player_id = p.player_id
GROUP BY p.player_id, p.player_name;

-- -----------------------------------------------------------------------------
-- 2. VW_BOWLING_SUMMARY : Career bowling KPIs (2008-2017 regular innings)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_bowling_summary AS
SELECT
    p.player_id,
    p.player_name,
    COUNT(DISTINCT f.match_id) AS matches_bowled,
    COUNT(*) AS innings,
    SUM(f.legal_balls) AS legal_balls,
    FLOOR(SUM(f.legal_balls) / 6) || '.' || MOD(SUM(f.legal_balls), 6) AS overs_display,
    ROUND(SUM(f.legal_balls) / 6.0, 4) AS overs_decimal,
    SUM(f.maidens) AS maidens,
    SUM(f.runs_conceded) AS runs_conceded,
    SUM(f.wickets) AS wickets,
    ROUND(SUM(f.runs_conceded) * 6.0 / NULLIF(SUM(f.legal_balls), 0), 2) AS economy,
    ROUND(SUM(f.runs_conceded) * 1.0 / NULLIF(SUM(f.wickets), 0), 2) AS bowling_avg,
    ROUND(SUM(f.legal_balls) * 1.0 / NULLIF(SUM(f.wickets), 0), 2) AS bowling_sr,
    SUM(CASE WHEN f.wickets = 4 THEN 1 ELSE 0 END) AS four_wickets,
    SUM(CASE WHEN f.wickets >= 5 THEN 1 ELSE 0 END) AS five_wickets
FROM FACT_BOWLING_INNINGS f
JOIN DIM_PLAYER p ON f.player_id = p.player_id
GROUP BY p.player_id, p.player_name;

-- -----------------------------------------------------------------------------
-- 3. VW_SEASON_TOP_BATTERS : Season batting leaderboard with RANK & DENSE_RANK
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_season_top_batters AS
WITH agg AS (
    SELECT
        f.season,
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id) AS matches_batted,
        COUNT(*) AS innings,
        SUM(f.is_not_out) AS not_outs,
        SUM(f.is_dismissed) AS dismissals,
        SUM(f.runs) AS runs,
        SUM(f.balls_faced) AS balls_faced,
        MAX(f.runs) AS hs_runs,
        ROUND(SUM(f.runs) * 1.0 / NULLIF(SUM(f.is_dismissed), 0), 2) AS batting_avg,
        ROUND(SUM(f.runs) * 100.0 / NULLIF(SUM(f.balls_faced), 0), 2) AS strike_rate,
        SUM(f.fours) AS fours,
        SUM(f.sixes) AS sixes
    FROM FACT_BATTING_INNINGS f
    JOIN DIM_PLAYER p ON f.player_id = p.player_id
    GROUP BY f.season, p.player_id, p.player_name
)
SELECT
    agg.*,
    RANK() OVER (PARTITION BY season ORDER BY runs DESC) AS season_rank,
    DENSE_RANK() OVER (PARTITION BY season ORDER BY runs DESC) AS season_dense_rank,
    ROW_NUMBER() OVER (
        PARTITION BY season
        ORDER BY runs DESC, strike_rate DESC, balls_faced ASC, player_name ASC
    ) AS season_row_num
FROM agg;

-- -----------------------------------------------------------------------------
-- 4. VW_SEASON_TOP_BOWLERS : Season bowling leaderboard with RANK & DENSE_RANK
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_season_top_bowlers AS
WITH agg AS (
    SELECT
        f.season,
        p.player_id,
        p.player_name,
        COUNT(DISTINCT f.match_id) AS matches_bowled,
        COUNT(*) AS innings,
        SUM(f.legal_balls) AS legal_balls,
        FLOOR(SUM(f.legal_balls) / 6) || '.' || MOD(SUM(f.legal_balls), 6) AS overs_display,
        SUM(f.maidens) AS maidens,
        SUM(f.runs_conceded) AS runs_conceded,
        SUM(f.wickets) AS wickets,
        ROUND(SUM(f.runs_conceded) * 6.0 / NULLIF(SUM(f.legal_balls), 0), 2) AS economy,
        ROUND(SUM(f.runs_conceded) * 1.0 / NULLIF(SUM(f.wickets), 0), 2) AS bowling_avg,
        ROUND(SUM(f.legal_balls) * 1.0 / NULLIF(SUM(f.wickets), 0), 2) AS bowling_sr
    FROM FACT_BOWLING_INNINGS f
    JOIN DIM_PLAYER p ON f.player_id = p.player_id
    GROUP BY f.season, p.player_id, p.player_name
)
SELECT
    agg.*,
    RANK() OVER (PARTITION BY season ORDER BY wickets DESC) AS season_rank,
    DENSE_RANK() OVER (PARTITION BY season ORDER BY wickets DESC) AS season_dense_rank,
    ROW_NUMBER() OVER (
        PARTITION BY season
        ORDER BY wickets DESC, economy ASC, bowling_avg ASC, player_name ASC
    ) AS season_row_num
FROM agg;

-- -----------------------------------------------------------------------------
-- 5. VW_PLAYER_COMPARISON : Unified all-rounder profile per player (2008-2017)
-- -----------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_player_comparison AS
SELECT
    p.player_id,
    p.player_name,
    NVL(b.matches_batted, 0) AS bat_matches,
    NVL(b.innings, 0) AS bat_innings,
    NVL(b.not_outs, 0) AS not_outs,
    NVL(b.runs, 0) AS runs_scored,
    b.batting_avg,
    b.strike_rate AS batting_sr,
    NVL(b.fours, 0) AS fours,
    NVL(b.sixes, 0) AS sixes,
    NVL(b.hundreds, 0) AS hundreds,
    NVL(b.fifties, 0) AS fifties,
    NVL(w.matches_bowled, 0) AS bowl_matches,
    NVL(w.innings, 0) AS bowl_innings,
    NVL(w.overs_display, '0.0') AS overs_bowled,
    NVL(w.runs_conceded, 0) AS runs_conceded,
    NVL(w.wickets, 0) AS wickets,
    w.economy,
    w.bowling_avg,
    w.bowling_sr
FROM DIM_PLAYER p
LEFT JOIN vw_batting_summary b ON p.player_id = b.player_id
LEFT JOIN vw_bowling_summary w ON p.player_id = w.player_id
WHERE p.only_in_2018_2019_pom = 0;
