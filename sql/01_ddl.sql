-- =============================================================================
-- 01_ddl.sql : Oracle SQL Star Schema DDL for IPL Player Performance Dashboard
-- Student    : Kamlesh Kumar (Roll No: 2500320100602)
-- Target DB  : Oracle Database 21c XE / 23ai Free (gvenzl/oracle-xe)
-- Notes      : Run this script first to create all dimension and fact tables
--              with Primary Keys, Foreign Keys, CHECK constraints, and indexes.
-- =============================================================================

-- Clean re-run helper: drop tables if they already exist (ignore ORA-00942)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_BOWLING_INNINGS',
            'FACT_BATTING_INNINGS',
            'FACT_DELIVERIES',
            'DIM_MATCH',
            'DIM_PLAYER',
            'DIM_VENUE',
            'DIM_TEAM',
            'DIM_SEASON'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- -----------------------------------------------------------------------------
-- 1. DIM_SEASON (12 rows: 2008-2019, tracks ball-by-ball coverage per season)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_SEASON (
    season                    NUMBER(4)     NOT NULL,
    total_matches             NUMBER(4)     NOT NULL,
    completed_matches         NUMBER(4)     NOT NULL,
    matches_with_ball_data    NUMBER(4)     NOT NULL,
    matches_missing_ball_data NUMBER(4)     NOT NULL,
    has_full_ball_data        NUMBER(1)     NOT NULL,
    season_start_date         DATE          NOT NULL,
    season_end_date           DATE          NOT NULL,
    CONSTRAINT pk_dim_season PRIMARY KEY (season),
    CONSTRAINT chk_dim_season_flag CHECK (has_full_ball_data IN (0, 1))
);

-- -----------------------------------------------------------------------------
-- 2. DIM_TEAM (13 canonical IPL franchises)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_TEAM (
    team_id     NUMBER(5)      NOT NULL,
    team_name   VARCHAR2(100)  NOT NULL,
    raw_aliases VARCHAR2(300),
    CONSTRAINT pk_dim_team PRIMARY KEY (team_id),
    CONSTRAINT uq_dim_team_name UNIQUE (team_name)
);

-- -----------------------------------------------------------------------------
-- 3. DIM_VENUE (33 canonical venues with standardised cities)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_VENUE (
    venue_id       NUMBER(5)      NOT NULL,
    venue_name     VARCHAR2(150)  NOT NULL,
    city           VARCHAR2(80)   NOT NULL,
    matches_hosted NUMBER(4)      NOT NULL,
    CONSTRAINT pk_dim_venue PRIMARY KEY (venue_id),
    CONSTRAINT uq_dim_venue_city UNIQUE (venue_name, city)
);

-- -----------------------------------------------------------------------------
-- 4. DIM_PLAYER (512 players across batter, bowler, non-striker, fielder, POM)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_PLAYER (
    player_id             NUMBER(6)      NOT NULL,
    player_name           VARCHAR2(100)  NOT NULL,
    is_batsman            NUMBER(1)      DEFAULT 0 NOT NULL,
    is_bowler             NUMBER(1)      DEFAULT 0 NOT NULL,
    is_fielder            NUMBER(1)      DEFAULT 0 NOT NULL,
    only_in_2018_2019_pom NUMBER(1)      DEFAULT 0 NOT NULL,
    CONSTRAINT pk_dim_player PRIMARY KEY (player_id),
    CONSTRAINT uq_dim_player_name UNIQUE (player_name),
    CONSTRAINT chk_dim_player_flags CHECK (
        is_batsman IN (0, 1)
        AND is_bowler IN (0, 1)
        AND is_fielder IN (0, 1)
        AND only_in_2018_2019_pom IN (0, 1)
    )
);

-- -----------------------------------------------------------------------------
-- 5. DIM_MATCH (756 matches across 2008-2019; has_ball_data = 1 for 2008-2017)
-- -----------------------------------------------------------------------------
CREATE TABLE DIM_MATCH (
    match_id           NUMBER(8)      NOT NULL,
    season             NUMBER(4)      NOT NULL,
    match_date         DATE           NOT NULL,
    venue_id           NUMBER(5)      NOT NULL,
    team1_id           NUMBER(5)      NOT NULL,
    team2_id           NUMBER(5)      NOT NULL,
    toss_winner_id     NUMBER(5)      NOT NULL,
    toss_decision      VARCHAR2(10)   NOT NULL,
    result             VARCHAR2(20)   NOT NULL,
    dl_applied         NUMBER(1)      NOT NULL,
    winner_id          NUMBER(5),
    win_by_runs        NUMBER(4)      DEFAULT 0 NOT NULL,
    win_by_wickets     NUMBER(2)      DEFAULT 0 NOT NULL,
    player_of_match    VARCHAR2(100),
    umpire1            VARCHAR2(100),
    umpire2            VARCHAR2(100),
    umpire3            VARCHAR2(100),
    has_ball_data      NUMBER(1)      NOT NULL,
    is_completed_match NUMBER(1)      NOT NULL,
    CONSTRAINT pk_dim_match PRIMARY KEY (match_id),
    CONSTRAINT fk_match_season FOREIGN KEY (season) REFERENCES DIM_SEASON (season),
    CONSTRAINT fk_match_venue FOREIGN KEY (venue_id) REFERENCES DIM_VENUE (venue_id),
    CONSTRAINT fk_match_team1 FOREIGN KEY (team1_id) REFERENCES DIM_TEAM (team_id),
    CONSTRAINT fk_match_team2 FOREIGN KEY (team2_id) REFERENCES DIM_TEAM (team_id),
    CONSTRAINT fk_match_toss FOREIGN KEY (toss_winner_id) REFERENCES DIM_TEAM (team_id),
    CONSTRAINT fk_match_winner FOREIGN KEY (winner_id) REFERENCES DIM_TEAM (team_id),
    CONSTRAINT chk_match_toss_dec CHECK (toss_decision IN ('bat', 'field')),
    CONSTRAINT chk_match_result CHECK (result IN ('normal', 'tie', 'no result')),
    CONSTRAINT chk_match_flags CHECK (
        dl_applied IN (0, 1)
        AND has_ball_data IN (0, 1)
        AND is_completed_match IN (0, 1)
    )
);

-- -----------------------------------------------------------------------------
-- 6. FACT_DELIVERIES (150,460 ball-by-ball records for 2008-2017)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_DELIVERIES (
    delivery_id           NUMBER(9)     NOT NULL,
    match_id              NUMBER(8)     NOT NULL,
    season                NUMBER(4)     NOT NULL,
    inning                NUMBER(1)     NOT NULL,
    batting_team_id       NUMBER(5)     NOT NULL,
    bowling_team_id       NUMBER(5)     NOT NULL,
    over_num              NUMBER(2)     NOT NULL,
    raw_ball              NUMBER(2)     NOT NULL,
    ball_in_over          NUMBER(2)     NOT NULL,
    batsman_id            NUMBER(6)     NOT NULL,
    non_striker_id        NUMBER(6)     NOT NULL,
    bowler_id             NUMBER(6)     NOT NULL,
    is_super_over         NUMBER(1)     NOT NULL,
    wide_runs             NUMBER(2)     NOT NULL,
    bye_runs              NUMBER(2)     NOT NULL,
    legbye_runs           NUMBER(2)     NOT NULL,
    noball_runs           NUMBER(2)     NOT NULL,
    penalty_runs          NUMBER(2)     NOT NULL,
    batsman_runs          NUMBER(2)     NOT NULL,
    extra_runs            NUMBER(2)     NOT NULL,
    total_runs            NUMBER(2)     NOT NULL,
    player_dismissed_id   NUMBER(6),
    dismissal_kind        VARCHAR2(30),
    fielder_id            NUMBER(6),
    is_substitute_fielder NUMBER(1)     DEFAULT 0 NOT NULL,
    is_legal_ball         NUMBER(1)     NOT NULL,
    is_ball_faced         NUMBER(1)     NOT NULL,
    bowler_runs_conceded  NUMBER(2)     NOT NULL,
    is_bowler_wicket      NUMBER(1)     NOT NULL,
    match_phase           VARCHAR2(20)  NOT NULL,
    CONSTRAINT pk_fact_deliveries PRIMARY KEY (delivery_id),
    CONSTRAINT uq_fact_deliv_ball UNIQUE (match_id, inning, over_num, ball_in_over),
    CONSTRAINT fk_deliv_match FOREIGN KEY (match_id) REFERENCES DIM_MATCH (match_id),
    CONSTRAINT fk_deliv_season FOREIGN KEY (season) REFERENCES DIM_SEASON (season),
    CONSTRAINT fk_deliv_bat_team FOREIGN KEY (batting_team_id) REFERENCES DIM_TEAM (team_id),
    CONSTRAINT fk_deliv_bowl_team FOREIGN KEY (bowling_team_id) REFERENCES DIM_TEAM (team_id),
    CONSTRAINT fk_deliv_batsman FOREIGN KEY (batsman_id) REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT fk_deliv_non_striker FOREIGN KEY (non_striker_id) REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT fk_deliv_bowler FOREIGN KEY (bowler_id) REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT fk_deliv_dismissed FOREIGN KEY (player_dismissed_id) REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT fk_deliv_fielder FOREIGN KEY (fielder_id) REFERENCES DIM_PLAYER (player_id),
    CONSTRAINT chk_deliv_flags CHECK (
        is_super_over IN (0, 1)
        AND is_legal_ball IN (0, 1)
        AND is_ball_faced IN (0, 1)
        AND is_bowler_wicket IN (0, 1)
        AND is_substitute_fielder IN (0, 1)
    )
);

-- -----------------------------------------------------------------------------
-- 7. FACT_BATTING_INNINGS (9,550 regular-innings batting records, 2008-2017)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_BATTING_INNINGS (
    match_id       NUMBER(8)      NOT NULL,
    season         NUMBER(4)      NOT NULL,
    inning         NUMBER(1)      NOT NULL,
    player_id      NUMBER(6)      NOT NULL,
    batting_team   VARCHAR2(100)  NOT NULL,
    bowling_team   VARCHAR2(100)  NOT NULL,
    runs           NUMBER(4)      NOT NULL,
    balls_faced    NUMBER(4)      NOT NULL,
    fours          NUMBER(3)      NOT NULL,
    sixes          NUMBER(3)      NOT NULL,
    dot_balls      NUMBER(4)      NOT NULL,
    is_dismissed   NUMBER(1)      NOT NULL,
    dismissal_kind VARCHAR2(30),
    is_not_out     NUMBER(1)      NOT NULL,
    strike_rate    NUMBER(7, 2),
    CONSTRAINT pk_fact_bat_inn PRIMARY KEY (match_id, inning, player_id),
    CONSTRAINT fk_bat_inn_match FOREIGN KEY (match_id) REFERENCES DIM_MATCH (match_id),
    CONSTRAINT fk_bat_inn_season FOREIGN KEY (season) REFERENCES DIM_SEASON (season),
    CONSTRAINT fk_bat_inn_player FOREIGN KEY (player_id) REFERENCES DIM_PLAYER (player_id)
);

-- -----------------------------------------------------------------------------
-- 8. FACT_BOWLING_INNINGS (7,571 regular-innings bowling records, 2008-2017)
-- -----------------------------------------------------------------------------
CREATE TABLE FACT_BOWLING_INNINGS (
    match_id           NUMBER(8)      NOT NULL,
    season             NUMBER(4)      NOT NULL,
    inning             NUMBER(1)      NOT NULL,
    player_id          NUMBER(6)      NOT NULL,
    bowling_team       VARCHAR2(100)  NOT NULL,
    batting_team       VARCHAR2(100)  NOT NULL,
    total_balls_bowled NUMBER(3)      NOT NULL,
    legal_balls        NUMBER(3)      NOT NULL,
    overs_decimal      NUMBER(6, 4)   NOT NULL,
    overs_display      VARCHAR2(10)   NOT NULL,
    maidens            NUMBER(2)      NOT NULL,
    runs_conceded      NUMBER(4)      NOT NULL,
    wickets            NUMBER(2)      NOT NULL,
    wides              NUMBER(2)      NOT NULL,
    noballs            NUMBER(2)      NOT NULL,
    dot_balls          NUMBER(3)      NOT NULL,
    fours_conceded     NUMBER(3)      NOT NULL,
    sixes_conceded     NUMBER(3)      NOT NULL,
    economy            NUMBER(6, 2),
    bowling_avg        NUMBER(7, 2),
    bowling_sr         NUMBER(7, 2),
    CONSTRAINT pk_fact_bowl_inn PRIMARY KEY (match_id, inning, player_id),
    CONSTRAINT fk_bowl_inn_match FOREIGN KEY (match_id) REFERENCES DIM_MATCH (match_id),
    CONSTRAINT fk_bowl_inn_season FOREIGN KEY (season) REFERENCES DIM_SEASON (season),
    CONSTRAINT fk_bowl_inn_player FOREIGN KEY (player_id) REFERENCES DIM_PLAYER (player_id)
);

-- Helpful query-performance indexes on foreign keys
CREATE INDEX idx_deliv_batsman ON FACT_DELIVERIES (batsman_id, is_super_over);
CREATE INDEX idx_deliv_bowler ON FACT_DELIVERIES (bowler_id, is_super_over);
CREATE INDEX idx_deliv_season ON FACT_DELIVERIES (season, is_super_over);
CREATE INDEX idx_match_season ON DIM_MATCH (season, has_ball_data);
