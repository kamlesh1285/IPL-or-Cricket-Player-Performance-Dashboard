# Problem Statement and KPI Definitions

**Student:** Kamlesh Kumar (Roll No: `2500320100602`)  
**Programme:** B.Tech 2nd Year, Data Analytics (ABES)  
**Project:** IPL or Cricket Player Performance Dashboard (Project No. 21)

---

## 1. Problem Statement

Cricket franchises, analysts, and broadcasters rely on granular ball-by-ball and match-level performance metrics to evaluate players across seasons, match phases (Powerplay, Middle, Death), and venues. Raw IPL ball-by-ball datasets contain subtle cricket-specific edge cases—such as not-out innings, wides and no-balls, super overs, non-bowler dismissals (run outs, retired hurt), inconsistent franchise/venue names across seasons, and missing ball-by-ball records for recent seasons—that distort naive aggregations if not handled rigorously.

This project builds an end-to-end analytics pipeline using **Python**, **Oracle SQL**, and **Power BI** to clean, model, validate, and visualise IPL player and team performance, ensuring every KPI matches official cricket scoring rules and passes cross-tool reconciliation (Python vs. Oracle SQL vs. manual calculation vs. official IPL Top-100 benchmarks).

---

## 2. Objectives and Scope

### Objectives
1. **Data Profiling & Cleaning (Python):** Standardise team and venue names across seasons, parse match dates, flag super overs, investigate duplicate ball keys, handle incomplete/shortened innings fairly, and explicitly document the 2018–2019 missing ball-by-ball data gap.
2. **Relational / Star-Schema Modelling (Oracle SQL):** Design and load a star schema (`FACT_DELIVERIES`, `DIM_PLAYER`, `DIM_TEAM`, `DIM_MATCH`, `DIM_SEASON`, `DIM_VENUE`, plus innings-level facts/views) with primary/foreign keys, analytical queries, and reusable views.
3. **KPI Verification:** Reconcile computed batting and bowling KPIs for 5 sample players across Python (pandas), Oracle SQL, manual match-level checks, and official IPL career totals (`Top_100_batsman.xlsx`, `Top_100_bowlers.xlsx`).
4. **Interactive Visualisation (Power BI):** Provide a multi-page dashboard with Overview, Player Cards, Top Performers by Season, Player Comparison, and Team & Venue analysis, complete with slicers, drill-downs, and explicit data-coverage banners.

### Scope & Data Coverage
- **Match-level scope:** Seasons **2008–2019** (all 756 matches in `matches.csv`: match results, toss impact, venues, and Player of the Match).
- **Ball-by-ball scope:** Seasons **2008–2017** (636 matches, 150,460 deliveries in `deliveries.csv`). Seasons 2018 and 2019 (120 matches) have `has_ball_data = 0` (`False`).
- **Super Overs:** Balls with `is_super_over = 1` are retained in `deliveries_cleaned.csv` and `FACT_DELIVERIES` with their flag preserved, and **excluded** from standard season/career batting and bowling totals (per official T20/IPL statistical conventions).

---

## 3. Batting KPI Definitions

All standard batting KPIs are computed over regular-innings deliveries (`is_super_over = 0`).

| KPI | Formula | Exact Column Logic (`deliveries_cleaned`) | Edge Cases & Rule Choices |
|---|---|---|---|
| **Runs** | $\sum \text{batsman\_runs}$ | `SUM(batsman_runs)` grouped by `batsman` | Excludes all extras (`wide_runs`, `bye_runs`, `legbye_runs`, `noball_runs`, `penalty_runs`). |
| **Balls Faced (BF)** | Count of deliveries faced excluding wides | `COUNT(*)` where `wide_runs = 0` | No-balls (`noball_runs > 0`) **count** as balls faced by the batter; wides (`wide_runs > 0`) do **not** count as balls faced. |
| **Innings Batted (Inns)** | Distinct `(match_id, inning)` where player batted | Distinct `(match_id, inning)` where player appears as `batsman` (or `non_striker` if dismissed without facing a ball—e.g. run out at non-striker's end—or `player_dismissed`) | Standard IPL stats count an innings if the batter faced $\ge 1$ ball or was dismissed (including diamond duck / run out at non-striker's end). Both `batsman` appearances and `player_dismissed` occurrences are unioned for `(match_id, inning)`. |
| **Dismissals** | Innings in which batter was dismissed | `COUNT(DISTINCT match_id || '-' || inning)` where `player_dismissed = player` AND `dismissal_kind != 'retired hurt'` | **`retired hurt`** is **excluded** from dismissals (it is treated as a not-out for batting average, per MCC/IPL laws). **`retired out`** (if present) counts as a dismissal. |
| **Not Outs (NO)** | $\text{Innings Batted} - \text{Dismissals}$ | `innings_batted - dismissals` | An innings where the player batted and was either never dismissed or `retired hurt` is flagged `is_not_out = 1`. |
| **Batting Average** | $\dfrac{\text{Runs}}{\text{Dismissals}}$ | `Runs / Dismissals` when `Dismissals > 0`, else `NULL` | Never divide by zero or return `Infinity`. Players with 0 dismissals have `NULL` Batting Average. |
| **Strike Rate (SR)** | $\dfrac{\text{Runs}}{\text{Balls Faced}} \times 100$ | `(Runs * 100.0) / Balls_Faced` when `Balls_Faced > 0`, else `NULL` | Rounded to 2 decimal places for display; full precision kept in intermediate calculations. |
| **Fours (4s)** | Count of boundary fours | `COUNT(*)` where `batsman_runs = 4` | Boundary 4s only (`batsman_runs = 4`). Overthrows that make a run total 4 are still coded in `batsman_runs` in Kaggle data; we follow `batsman_runs = 4`. |
| **Sixes (6s)** | Count of boundary sixes | `COUNT(*)` where `batsman_runs = 6` | `batsman_runs = 6`. |
| **Highest Score (HS)** | Maximum innings runs | `MAX(innings_runs)` with `*` suffix if `is_not_out = 1` on that highest score (if both an out and not-out equal max exist, not-out takes precedence) | Stored numerically (`hs_runs`) plus display string (`hs_display`, e.g., `113*`) so sorting works numerically while cards display `*`. |
| **Fifties (50s)** | Innings with $50 \le \text{innings\_runs} \le 99$ | `COUNT(*)` where `50 <= innings_runs <= 99` | Standard cricket rule: scores $\ge 100$ count as 100s, not additionally as 50s. |
| **Hundreds (100s)** | Innings with $\text{innings\_runs} \ge 100$ | `COUNT(*)` where `innings_runs >= 100` | — |

---

## 4. Bowling KPI Definitions

All standard bowling KPIs are computed over regular-innings deliveries (`is_super_over = 0`).

| KPI | Formula | Exact Column Logic (`deliveries_cleaned`) | Edge Cases & Rule Choices |
|---|---|---|---|
| **Legal Balls** | Balls excluding wides and no-balls | `COUNT(*)` where `wide_runs = 0 AND noball_runs = 0` | Wides and no-balls must be re-bowled and do not count towards legal deliveries or overs. |
| **Overs** | $\dfrac{\text{Legal Balls}}{6}$ (decimal) | `Legal_Balls / 6.0` for math; `FLOOR(Legal_Balls/6) || '.' || MOD(Legal_Balls, 6)` for cricket display (e.g., `3.4`) | **Important:** Cricket overs notation (`3.4` meaning 3 overs and 4 balls = `3.6667` decimal overs) must **never** be used directly as a divisor for Economy. Always divide by `Legal_Balls / 6.0`. |
| **Runs Conceded** | $\text{total\_runs} - \text{bye\_runs} - \text{legbye\_runs} - \text{penalty\_runs}$ | `SUM(total_runs - bye_runs - legbye_runs - penalty_runs)` | Equivalent to `batsman_runs + wide_runs + noball_runs`. Byes, leg-byes, and penalty runs are charged to team extras, not the bowler. |
| **Wickets** | Bowler-credited dismissals | `COUNT(*)` where `player_dismissed IS NOT NULL` AND `dismissal_kind NOT IN ('run out', 'retired hurt', 'obstructing the field')` | Only `caught`, `bowled`, `lbw`, `caught and bowled`, `stumped`, and `hit wicket` are credited to the bowler. |
| **Economy Rate (Econ)** | $\dfrac{\text{Runs Conceded}}{\text{Legal Balls} / 6}$ | `(Runs_Conceded * 6.0) / Legal_Balls` when `Legal_Balls > 0`, else `NULL` | Protected against division by zero. |
| **Bowling Average** | $\dfrac{\text{Runs Conceded}}{\text{Wickets}}$ | `Runs_Conceded / Wickets` when `Wickets > 0`, else `NULL` | Returned as `NULL` when `Wickets = 0`. |
| **Bowling Strike Rate** | $\dfrac{\text{Legal Balls}}{\text{Wickets}}$ | `Legal_Balls * 1.0 / Wickets` when `Wickets > 0`, else `NULL` | Measures legal balls bowled per wicket taken. Returned as `NULL` when `Wickets = 0`. |
| **4-Wicket / 5-Wicket Hauls** | Innings with $4$ or $\ge 5$ wickets | `4w`: `wickets = 4`; `5w`: `wickets >= 5` per `(match_id, inning, bowler)` | Consistent with official IPL tables (`4w` and `5w` are mutually exclusive). |

---

## 5. Team, Match, and Season KPIs

| KPI | Formula | Scope & Logic |
|---|---|---|
| **Matches Played** | Total matches where `team1 = team OR team2 = team` | Computed on `matches_cleaned` across **2008–2019** (all 756 matches). |
| **Wins** | Count of matches where `winner = team` | Excludes `"no result"` matches (`winner` is NULL). Tied matches resolved by Super Over already record the Super Over winner in `winner`. |
| **Win Percentage** | $\dfrac{\text{Wins}}{\text{Completed Matches (excl. No Result)}} \times 100$ | Denominator excludes `result = 'no result'` matches (4 matches) so abandoned games do not penalise win %. Both raw win % and completed-match win % are documented. |
| **Toss-to-Win %** | $\dfrac{\text{Matches where toss\_winner = winner}}{\text{Completed Matches}} \times 100$ | Evaluates toss advantage across seasons and venues. |
| **Match Phase Split** | Powerplay: `over BETWEEN 1 AND 6`<br>Middle: `over BETWEEN 7 AND 15`<br>Death: `over BETWEEN 16 AND 20` | Used in insights and SQL/Python breakdowns (2008–2017 ball data). |

---

## 6. Ranking & Tie-Breaking Policy

1. **Top-N Leaderboards:** Uses SQL `RANK()` (standard competition ranking: `1, 2, 2, 4`) when showing official leaderboard positions, and `DENSE_RANK()` (`1, 2, 2, 3`) when contiguous rank tiers are required without gaps.
2. **Deterministic Ordering (`ROW_NUMBER()`):** Whenever a strict single-row-per-rank ordering is needed (e.g., picking exact Top 10 rows), ties are broken deterministically:
   - **Batting:** `runs DESC, strike_rate DESC, balls_faced ASC, player_name ASC`
   - **Bowling:** `wickets DESC, economy ASC, bowling_average ASC, player_name ASC`
3. **Ambiguities Logged:**
   - **Duplicate ball keys:** Re-bowled deliveries (wides/no-balls) or data-entry quirks in `deliveries.csv` are investigated before any deduplication (never blindly dropped).
   - **Non-striker run-out:** A non-striker run out without facing a ball appears in `non_striker` and `player_dismissed` rather than `batsman`; our innings-batted logic accounts for `player_dismissed` so dismissed non-strikers are never missed.
   - **Official Top-100 differences:** Official IPL spreadsheets include seasons 2018–2019 (and possibly super-over/data-provider adjustments), whereas `deliveries.csv` ends at 2017. Differences are reconciled and documented rather than forced.
