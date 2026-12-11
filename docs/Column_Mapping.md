# Column Mapping & Raw Data Profile

**Project:** IPL or Cricket Player Performance Dashboard  
**Author:** Kamlesh Kumar (Roll No: `2500320100602`)

This document profiles every raw source file in `data/raw/` and maps raw column names, data types, and known anomalies to the cleaned analytical tables and star schema.

---

## 1. Raw File Inventory

| File | Format | Rows | Columns | Coverage / Purpose |
|---|---|---|---|---|
| `matches.csv` | CSV | 756 | 18 | Match-level metadata for IPL seasons **2008–2019** (12 seasons) |
| `deliveries.csv` | CSV | 150,460 | 21 | Ball-by-ball records for **636 matches** across **2008–2017** (10 seasons) |
| `Top_100_batsman.xlsx` | Excel | 100 | 14 | Official IPL career batting leaderboard (through 2019) — **verification only** |
| `Top_100_bowlers.xlsx` | Excel | 100 | 13 | Official IPL career bowling leaderboard (through 2019) — **verification only** |
| `Auction.xlsx` | Excel | 56 | 5 | IPL auction buys (2013–2020 sample, mostly 2020) — **optional insight only** |

---

## 2. `matches.csv` (756 rows × 18 columns)

| Raw Column | Raw Dtype | Nulls | Unique | Cleaned Column(s) / Target Table | Notes & Transformations |
|---|---|---|---|---|---|
| `id` | `int64` | 0 | 756 | `match_id` (`DIM_MATCH`, `matches_cleaned`) | Primary key (range 1–11415; 2018–2019 IDs jump into 7894–11415). |
| `season` | `int64` | 0 | 12 | `season` (`DIM_SEASON`, `DIM_MATCH`) | Years `2008` through `2019`. |
| `city` | `str` | 7 | 32 | `city` (`DIM_VENUE`, `matches_cleaned`) | All 7 nulls occur at `Dubai International Cricket Stadium` (2014); filled unambiguously with `Dubai`. `Bangalore` standardised to `Bengaluru`. |
| `date` | `str` | 0 | 546 | `match_date` (`DATE` / `YYYY-MM-DD`) | **Mixed formats:** Seasons 2008–2017 use `M/D/YYYY`; 2018–2019 use `D/M/YYYY` or `DD/MM/YY`. Parsed season-aware to ISO `YYYY-MM-DD`. |
| `team1` | `str` | 0 | 14 | `team1_id`, `team1_name` | Standardised via `TEAM_NAME_MAP` (e.g., `Rising Pune Supergiants` → `Rising Pune Supergiant`; `Delhi Daredevils` → `Delhi Capitals`). |
| `team2` | `str` | 0 | 14 | `team2_id`, `team2_name` | Same team standardisation mapping as `team1`. |
| `toss_winner` | `str` | 0 | 14 | `toss_winner_id`, `toss_winner_name` | Same team standardisation mapping. |
| `toss_decision` | `str` | 0 | 2 | `toss_decision` | Values: `field`, `bat`. |
| `result` | `str` | 0 | 3 | `result` | Values: `normal` (743), `tie` (9), `no result` (4). |
| `dl_applied` | `int64` | 0 | 2 | `dl_applied` | Binary flag (`0` / `1`) for Duckworth-Lewis adjusted matches. |
| `winner` | `str` | 4 | 14 | `winner_id`, `winner_name` | 4 nulls correspond strictly to `result = 'no result'` (matches `301`, `546`, `571`, `11340`). Preserved as `NULL`. |
| `win_by_runs` | `int64` | 0 | 89 | `win_by_runs` | Margin in runs (`0` when won by wickets, tie, or no result). |
| `win_by_wickets` | `int64` | 0 | 11 | `win_by_wickets` | Margin in wickets (`0` when won by runs, tie, or no result). |
| `player_of_match` | `str` | 4 | 226 | `player_of_match` | 4 nulls correspond strictly to `result = 'no result'`. Preserved as `NULL`. |
| `venue` | `str` | 0 | 41 | `venue_id`, `venue_name` (`DIM_VENUE`) | Variant stadium names consolidated (e.g., `Feroz Shah Kotla` / `Feroz Shah Kotla Ground`; `M Chinnaswamy Stadium` / `M. Chinnaswamy Stadium`; `MA Chidambaram Stadium, Chepauk` / `M. A. Chidambaram Stadium`; etc.). |
| `umpire1` | `str` | 2 | 61 | `umpire1` | 2 nulls in matches `5` (2017) and `11413` (2019). Left `NULL` (not invented). |
| `umpire2` | `str` | 2 | 65 | `umpire2` | Same 2 matches as `umpire1`. Left `NULL`. |
| `umpire3` | `str` | 637 | 25 | `umpire3` | Only populated mostly in 2018–2019 (119 non-null rows). Left `NULL` where missing. |
| *(Derived)* | `bool` / `int` | 0 | 2 | `has_ball_data` | `1` for 636 matches (2008–2017), `0` for 120 matches (2018–2019). |

---

## 3. `deliveries.csv` (150,460 rows × 21 columns)

| Raw Column | Raw Dtype | Nulls | Unique | Cleaned Column / Target | Notes & Transformations |
|---|---|---|---|---|---|
| *(Derived)* | `int64` | 0 | 150,460 | `delivery_id` (`FACT_DELIVERIES` PK) | Surrogate 1-based sequence key (`1..150460`). |
| `match_id` | `int64` | 0 | 636 | `match_id` (FK → `DIM_MATCH`) | 0 orphan IDs; every `match_id` matches `matches.csv.id`. |
| `inning` | `int64` | 0 | 4 | `inning` | `1`, `2` (regular innings); `3`, `4` (super overs). |
| `batting_team` | `str` | 0 | 14 | `batting_team_id` | Contains both `Rising Pune Supergiant` and `Rising Pune Supergiants`; standardised. |
| `bowling_team` | `str` | 0 | 14 | `bowling_team_id` | Standardised via `TEAM_NAME_MAP`. |
| `over` | `int64` | 0 | 20 | `over_num` | `1..20` in regular innings (`1` in super overs). |
| `ball` | `int64` | 0 | 9 | `raw_ball`, `ball_in_over` | Raw `ball` maxes at `9` and wraps to `1` on the 10th ball in 9 ten-ball overs; `ball_in_over` assigns true `1..N` sequence per over. |
| `batsman` | `str` | 0 | 461 | `batsman_id`, `batsman` | Player name with initials (e.g., `V Kohli`). |
| `non_striker` | `str` | 0 | 458 | `non_striker_id`, `non_striker` | Player at non-striker end. |
| `bowler` | `str` | 0 | 356 | `bowler_id`, `bowler` | Bowler delivering the ball. |
| `is_super_over` | `int64` | 0 | 2 | `is_super_over` | `1` for 81 balls across 7 super-over matches; excluded from standard season KPIs. |
| `wide_runs` | `int64` | 0 | 6 | `wide_runs` | Excluded from `balls_faced` and `legal_balls`. |
| `bye_runs` | `int64` | 0 | 5 | `bye_runs` | Excluded from bowler `runs_conceded`. |
| `legbye_runs` | `int64` | 0 | 6 | `legbye_runs` | Excluded from bowler `runs_conceded`. |
| `noball_runs` | `int64` | 0 | 5 | `noball_runs` | Counts as batter `balls_faced`, excluded from bowler `legal_balls`. |
| `penalty_runs` | `int64` | 0 | 2 | `penalty_runs` | Excluded from bowler `runs_conceded`. |
| `batsman_runs` | `int64` | 0 | 7 | `batsman_runs` | Runs scored by batter (`0..6`). |
| `extra_runs` | `int64` | 0 | 7 | `extra_runs` | Sum of extra runs on the delivery. |
| `total_runs` | `int64` | 0 | 8 | `total_runs` | `batsman_runs + extra_runs`. |
| `player_dismissed` | `str` | 143,022 | 436 | `player_dismissed_id` | Populated only on wicket deliveries (7,438 rows). |
| `dismissal_kind` | `str` | 143,022 | 9 | `dismissal_kind` | 9 kinds: `caught` (4,373), `bowled` (1,382), `run out` (755), `lbw` (455), `stumped` (243), `caught and bowled` (211), `retired hurt` (9), `hit wicket` (9), `obstructing the field` (1). |
| `fielder` | `str` | 145,091 | 451 | `fielder_id` | Populated on caught, run out, and stumped deliveries (5,369 rows). |

---

## 4. `Top_100_batsman.xlsx` (100 rows × 14 columns — Verification Only)

| Column | Dtype | Notes |
|---|---|---|
| `POS` | `int64` | Official career rank (`1..100`) |
| `PLAYER` | `str` | Full name; contains non-breaking spaces (`\xa0`) and missing spaces (e.g., `ViratKohli`). Cleaned before matching to `dim_player`. |
| `Mat` | `int64` | Matches played |
| `Inns` | `int64` | Innings batted |
| `NO` | `int64` | Not outs |
| `Runs` | `int64` | Career runs (through 2019) |
| `HS` | `object` | Highest score; includes `*` for not-out scores (e.g., `113`, `100*`) |
| `Avg` | `float64` | Career batting average |
| `BF` | `int64` | Balls faced |
| `SR` | `float64` | Batting strike rate |
| `100`, `50` | `int64` | Centuries and half-centuries |
| `4s`, `6s` | `int64` | Fours and sixes |

---

## 5. `Top_100_bowlers.xlsx` (100 rows × 13 columns — Verification Only)

| Column | Dtype | Notes |
|---|---|---|
| `POS` | `int64` | Official career rank (`1..100`) |
| `PLAYER` | `str` | Full name; contains `\xa0` and missing spaces (e.g., `LasithMalinga`). |
| `Mat`, `Inns` | `int64` | Matches and bowling innings |
| `Ov` | `float64` | Overs in cricket notation (e.g., `471.1` = 471 overs + 1 ball) |
| `Runs`, `Wkts` | `int64` | Runs conceded and wickets taken (through 2019) |
| `BBI` | `int64` | **Unreliable:** every row contains `0` — ignored per project specification |
| `Avg`, `Econ`, `SR` | `float64` | Career bowling average, economy rate, and strike rate |
| `4w`, `5w` | `int64` | 4-wicket and 5-wicket hauls |

---

## 6. `Auction.xlsx` (56 rows × 5 columns — Optional Insight)

| Column | Dtype | Notes |
|---|---|---|
| `TEAM` | `str` | Franchise name (11 unique values) |
| `PLAYER` | `str` | Full player name (43 unique players across 56 rows) |
| `TYPE` | `str` | Role (`All-Rounder`, `Batsman`, `Bowler`, `Wicket Keeper`) |
| `PRICE(In crore Indian Rupees)` | `float64` | Auction price in INR Crores |
| `YEAR` | `int64` | Auction year (7 unique years, primarily `2020`) |
