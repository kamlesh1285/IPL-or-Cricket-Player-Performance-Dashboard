-- =============================================================================
-- 03_queries.sql : Analytical Oracle SQL Queries for IPL Player Performance
-- Student        : Kamlesh Kumar (Roll No: 2500320100602)
-- Data Scope     : Match queries = 2008-2019 (756 matches)
--                  Ball-by-ball queries = 2008-2017 (636 matches, regular overs)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- QUERY 1: Top 5 Run-Scorers per Season (RANK, DENSE_RANK, ROW_NUMBER)
-- Demonstrates tie-breaking: Runs DESC, Strike Rate DESC, Balls Faced ASC, Name ASC
-- -----------------------------------------------------------------------------
WITH season_batting AS (
    SELECT
        d.season,
        p.player_name,
        SUM(d.batsman_runs) AS runs,
        SUM(d.is_ball_faced) AS balls_faced,
        ROUND(
            CASE WHEN SUM(d.is_ball_faced) > 0
                 THEN SUM(d.batsman_runs) * 100.0 / SUM(d.is_ball_faced)
                 ELSE NULL
            END, 2
        ) AS strike_rate
    FROM FACT_DELIVERIES d
    JOIN DIM_PLAYER p ON d.batsman_id = p.player_id
    WHERE d.is_super_over = 0
    GROUP BY d.season, p.player_name
),
ranked AS (
    SELECT
        season,
        player_name,
        runs,
        balls_faced,
        strike_rate,
        RANK() OVER (PARTITION BY season ORDER BY runs DESC) AS rank_pos,
        DENSE_RANK() OVER (PARTITION BY season ORDER BY runs DESC) AS dense_rank_pos,
        ROW_NUMBER() OVER (
            PARTITION BY season
            ORDER BY runs DESC, strike_rate DESC, balls_faced ASC, player_name ASC
        ) AS row_num
    FROM season_batting
)
SELECT *
FROM ranked
WHERE row_num <= 5
ORDER BY season, row_num;

-- -----------------------------------------------------------------------------
-- QUERY 2: Top 5 Wicket-Takers per Season (RANK, DENSE_RANK, ROW_NUMBER)
-- Excludes run out, retired hurt, obstructing the field via is_bowler_wicket = 1
-- -----------------------------------------------------------------------------
WITH season_bowling AS (
    SELECT
        d.season,
        p.player_name,
        SUM(d.is_bowler_wicket) AS wickets,
        SUM(d.bowler_runs_conceded) AS runs_conceded,
        SUM(d.is_legal_ball) AS legal_balls,
        ROUND(
            CASE WHEN SUM(d.is_legal_ball) > 0
                 THEN SUM(d.bowler_runs_conceded) * 6.0 / SUM(d.is_legal_ball)
                 ELSE NULL
            END, 2
        ) AS economy
    FROM FACT_DELIVERIES d
    JOIN DIM_PLAYER p ON d.bowler_id = p.player_id
    WHERE d.is_super_over = 0
    GROUP BY d.season, p.player_name
),
ranked AS (
    SELECT
        season,
        player_name,
        wickets,
        runs_conceded,
        FLOOR(legal_balls / 6) || '.' || MOD(legal_balls, 6) AS overs_display,
        economy,
        RANK() OVER (PARTITION BY season ORDER BY wickets DESC) AS rank_pos,
        DENSE_RANK() OVER (PARTITION BY season ORDER BY wickets DESC) AS dense_rank_pos,
        ROW_NUMBER() OVER (
            PARTITION BY season
            ORDER BY wickets DESC, economy ASC, runs_conceded ASC, player_name ASC
        ) AS row_num
    FROM season_bowling
)
SELECT *
FROM ranked
WHERE row_num <= 5
ORDER BY season, row_num;

-- -----------------------------------------------------------------------------
-- QUERY 3: Career Batting Average & Strike Rate per Player (2008-2017)
-- Explicitly handles Not-Out innings and returns NULL Average when Dismissals = 0
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(DISTINCT f.match_id) AS matches_batted,
    COUNT(*) AS innings_batted,
    SUM(f.is_not_out) AS not_outs,
    SUM(f.is_dismissed) AS dismissals,
    SUM(f.runs) AS total_runs,
    SUM(f.balls_faced) AS balls_faced,
    MAX(f.runs) AS highest_score_runs,
    ROUND(
        CASE WHEN SUM(f.is_dismissed) > 0
             THEN SUM(f.runs) * 1.0 / SUM(f.is_dismissed)
             ELSE NULL
        END, 2
    ) AS batting_average,
    ROUND(
        CASE WHEN SUM(f.balls_faced) > 0
             THEN SUM(f.runs) * 100.0 / SUM(f.balls_faced)
             ELSE NULL
        END, 2
    ) AS strike_rate,
    SUM(f.fours) AS fours,
    SUM(f.sixes) AS sixes,
    SUM(CASE WHEN f.runs >= 100 THEN 1 ELSE 0 END) AS hundreds,
    SUM(CASE WHEN f.runs BETWEEN 50 AND 99 THEN 1 ELSE 0 END) AS fifties
FROM FACT_BATTING_INNINGS f
JOIN DIM_PLAYER p ON f.player_id = p.player_id
GROUP BY p.player_name
ORDER BY total_runs DESC;

-- -----------------------------------------------------------------------------
-- QUERY 4: Career Bowling Economy, Average & Strike Rate per Player (2008-2017)
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(DISTINCT f.match_id) AS matches_bowled,
    COUNT(*) AS innings_bowled,
    SUM(f.legal_balls) AS legal_balls,
    FLOOR(SUM(f.legal_balls) / 6) || '.' || MOD(SUM(f.legal_balls), 6) AS overs_display,
    SUM(f.maidens) AS maidens,
    SUM(f.runs_conceded) AS runs_conceded,
    SUM(f.wickets) AS wickets,
    ROUND(
        CASE WHEN SUM(f.legal_balls) > 0
             THEN SUM(f.runs_conceded) * 6.0 / SUM(f.legal_balls)
             ELSE NULL
        END, 2
    ) AS economy,
    ROUND(
        CASE WHEN SUM(f.wickets) > 0
             THEN SUM(f.runs_conceded) * 1.0 / SUM(f.wickets)
             ELSE NULL
        END, 2
    ) AS bowling_average,
    ROUND(
        CASE WHEN SUM(f.wickets) > 0
             THEN SUM(f.legal_balls) * 1.0 / SUM(f.wickets)
             ELSE NULL
        END, 2
    ) AS bowling_strike_rate,
    SUM(CASE WHEN f.wickets = 4 THEN 1 ELSE 0 END) AS four_wickets,
    SUM(CASE WHEN f.wickets >= 5 THEN 1 ELSE 0 END) AS five_wickets
FROM FACT_BOWLING_INNINGS f
JOIN DIM_PLAYER p ON f.player_id = p.player_id
GROUP BY p.player_name
ORDER BY wickets DESC, economy ASC;

-- -----------------------------------------------------------------------------
-- QUERY 5: Real Ties in Season Batting & Bowling Ranks (Test Case: Ties in Rank)
-- -----------------------------------------------------------------------------
WITH sb AS (
    SELECT
        season,
        p.player_name,
        SUM(runs) AS runs,
        ROUND(SUM(runs) * 100.0 / NULLIF(SUM(balls_faced), 0), 2) AS strike_rate,
        RANK() OVER (PARTITION BY season ORDER BY SUM(runs) DESC) AS rnk,
        DENSE_RANK() OVER (PARTITION BY season ORDER BY SUM(runs) DESC) AS dense_rnk
    FROM FACT_BATTING_INNINGS f
    JOIN DIM_PLAYER p ON f.player_id = p.player_id
    GROUP BY season, p.player_name
),
tie_counts AS (
    SELECT season, runs, COUNT(*) AS tied_players
    FROM sb
    WHERE rnk <= 15
    GROUP BY season, runs
    HAVING COUNT(*) > 1
)
SELECT sb.season, sb.player_name, sb.runs, sb.strike_rate, sb.rnk, sb.dense_rnk
FROM sb
JOIN tie_counts tc ON sb.season = tc.season AND sb.runs = tc.runs
ORDER BY sb.season, sb.rnk, sb.strike_rate DESC;

-- -----------------------------------------------------------------------------
-- QUERY 6: Not-Out Innings Impact per Player (Test Case: Not-Out Innings)
-- Compares True Batting Average vs Naive Runs-per-Innings (min 30 innings)
-- -----------------------------------------------------------------------------
SELECT
    p.player_name,
    COUNT(*) AS innings,
    SUM(f.is_not_out) AS not_outs,
    SUM(f.is_dismissed) AS dismissals,
    SUM(f.runs) AS runs,
    ROUND(SUM(f.runs) * 1.0 / COUNT(*), 2) AS naive_runs_per_inns,
    ROUND(SUM(f.runs) * 1.0 / NULLIF(SUM(f.is_dismissed), 0), 2) AS true_batting_avg,
    ROUND(
        (SUM(f.runs) * 1.0 / NULLIF(SUM(f.is_dismissed), 0))
        - (SUM(f.runs) * 1.0 / COUNT(*)),
        2
    ) AS not_out_avg_boost
FROM FACT_BATTING_INNINGS f
JOIN DIM_PLAYER p ON f.player_id = p.player_id
GROUP BY p.player_name
HAVING COUNT(*) >= 30
ORDER BY not_out_avg_boost DESC;

-- -----------------------------------------------------------------------------
-- QUERY 7: Matches Without Ball-by-Ball Data (Test Case: Missing Balls Data)
-- -----------------------------------------------------------------------------
SELECT
    m.season,
    COUNT(*) AS total_matches,
    SUM(CASE WHEN m.has_ball_data = 1 THEN 1 ELSE 0 END) AS matches_with_balls,
    SUM(CASE WHEN m.has_ball_data = 0 THEN 1 ELSE 0 END) AS matches_without_balls,
    CASE
        WHEN SUM(CASE WHEN m.has_ball_data = 0 THEN 1 ELSE 0 END) = 0
        THEN 'Complete (2008-2017)'
        ELSE 'Missing Ball Data (Match-Level Only)'
    END AS coverage_status
FROM DIM_MATCH m
GROUP BY m.season
ORDER BY m.season;

-- -----------------------------------------------------------------------------
-- QUERY 8: Head-to-Head Batter vs Bowler Matchup (e.g., V Kohli vs SL Malinga)
-- -----------------------------------------------------------------------------
SELECT
    bat.player_name AS batsman,
    bowl.player_name AS bowler,
    COUNT(*) AS total_balls,
    SUM(d.is_ball_faced) AS balls_faced,
    SUM(d.batsman_runs) AS runs_scored,
    SUM(CASE WHEN d.batsman_runs = 4 THEN 1 ELSE 0 END) AS fours,
    SUM(CASE WHEN d.batsman_runs = 6 THEN 1 ELSE 0 END) AS sixes,
    SUM(d.is_bowler_wicket) AS dismissals,
    ROUND(SUM(d.batsman_runs) * 100.0 / NULLIF(SUM(d.is_ball_faced), 0), 2) AS strike_rate
FROM FACT_DELIVERIES d
JOIN DIM_PLAYER bat ON d.batsman_id = bat.player_id
JOIN DIM_PLAYER bowl ON d.bowler_id = bowl.player_id
WHERE d.is_super_over = 0
  AND bat.player_name IN ('V Kohli', 'RG Sharma', 'SK Raina')
  AND bowl.player_name IN ('SL Malinga', 'Harbhajan Singh')
GROUP BY bat.player_name, bowl.player_name
ORDER BY runs_scored DESC;

-- -----------------------------------------------------------------------------
-- QUERY 9: Match Phase Performance (Powerplay vs Middle vs Death, 2008-2017)
-- -----------------------------------------------------------------------------
SELECT
    CASE
        WHEN over_num BETWEEN 1 AND 6  THEN 'Powerplay (1-6)'
        WHEN over_num BETWEEN 7 AND 15 THEN 'Middle (7-15)'
        ELSE 'Death (16-20)'
    END AS match_phase,
    COUNT(*) AS total_deliveries,
    SUM(is_legal_ball) AS legal_balls,
    SUM(total_runs) AS total_runs,
    SUM(CASE WHEN player_dismissed_id IS NOT NULL THEN 1 ELSE 0 END) AS wickets,
    ROUND(SUM(total_runs) * 6.0 / NULLIF(SUM(is_legal_ball), 0), 2) AS run_rate,
    ROUND(
        SUM(CASE WHEN player_dismissed_id IS NOT NULL THEN 1 ELSE 0 END) * 6.0
        / NULLIF(SUM(is_legal_ball), 0),
        3
    ) AS wickets_per_over
FROM FACT_DELIVERIES
WHERE is_super_over = 0
GROUP BY
    CASE
        WHEN over_num BETWEEN 1 AND 6  THEN 'Powerplay (1-6)'
        WHEN over_num BETWEEN 7 AND 15 THEN 'Middle (7-15)'
        ELSE 'Death (16-20)'
    END
ORDER BY run_rate;
