# Data Quality Report

**Project:** IPL or Cricket Player Performance Dashboard  
**Student:** Kamlesh Kumar (Roll No: `2500320100602`)  
**Script:** [clean_data.py](file:///Users/kamleshkumar/Desktop/IPL-or-Cricket-Player-Performance-Dashboard/python/clean_data.py)

---

## 1. Executive Summary & Row Counts (Before vs. After)

| Table / File | Raw Rows | Cleaned Rows | Change & Explanation |
|---|---:|---:|---|
| `matches.csv` → `matches_cleaned.csv` | 756 | 756 | 0 rows dropped; dates parsed season-aware, 7 null cities filled from Dubai venue, `has_ball_data` added. |
| `deliveries.csv` → `deliveries_cleaned.csv` | 150,460 | 150,460 | **0 rows dropped**; 1 apparent full-row duplicate and 9 duplicate ball keys proved to be legitimate 10th deliveries in 10-ball overs (`ball` wrapped to `1`). Added `delivery_id` and corrected `ball_in_over`. |
| `dim_player.csv` | — | 512 | Union of batters, non-strikers, bowlers, dismissed players, fielders (with `(sub)` stripped), and 2018–2019 POM players. |
| `dim_team.csv` | — | 13 | Standardised from 14 raw names (`Rising Pune Supergiants` merged; `Delhi Daredevils` → `Delhi Capitals`). |
| `dim_venue.csv` | — | 33 | Standardised from 41 raw venue strings and 32 raw city strings. |
| `dim_season.csv` | — | 12 | Seasons `2008`–`2019` with match counts and ball-data coverage flags. |
| `batting_innings.csv` | — | 9,550 | Regular-innings (`is_super_over = 0`) batter innings records. |
| `bowling_innings.csv` | — | 7,571 | Regular-innings (`is_super_over = 0`) bowler innings records. |
| `season_batting_summary.csv` | — | 1,533 | Season-level batter aggregates with `RANK` and `DENSE_RANK`. |
| `season_bowling_summary.csv` | — | 1,142 | Season-level bowler aggregates with `RANK` and `DENSE_RANK`. |
| `player_name_mapping.csv` | — | 195 | Unique names across `Top_100_batsman.xlsx`, `Top_100_bowlers.xlsx`, and `Auction.xlsx` mapped to `dim_player`. |

---

## 2. Season-by-Season Ball Data Coverage (2008–2019)

**Critical Data Limitation:** `deliveries.csv` covers **636 of 756 matches (2008–2017 only)**. All **120 matches in 2018 and 2019** have **zero ball-by-ball records**.

| Season | Total Matches | Matches with Ball Data | Matches Missing Ball Data | Coverage Status |
|---|---:|---:|---:|---|
| 2008 | 58 | 58 | 0 | Full (100%) |
| 2009 | 57 | 57 | 0 | Full (100%) |
| 2010 | 60 | 60 | 0 | Full (100%) |
| 2011 | 73 | 73 | 0 | Full (100%) |
| 2012 | 74 | 74 | 0 | Full (100%) |
| 2013 | 76 | 76 | 0 | Full (100%) |
| 2014 | 60 | 60 | 0 | Full (100%) |
| 2015 | 59 | 59 | 0 | Full (100%) |
| 2016 | 60 | 60 | 0 | Full (100%) |
| 2017 | 59 | 59 | 0 | Full (100%) |
| 2018 | 60 | 0 | 60 | Missing ball data (`has_ball_data = 0`) |
| 2019 | 60 | 0 | 60 | Missing ball data (`has_ball_data = 0`) |
| **Total** | **756** | **636** | **120** | **84.1% of matches have ball data** |

Referential integrity check: `0` orphan `match_id` values exist in `deliveries.csv` (all 636 match IDs match `matches.csv`).

---

## 3. Null Value Audit & Remediation

### `matches.csv` (756 rows)
| Column | Nulls Before | Nulls After | Action Taken & Justification |
|---|---:|---:|---|
| `city` | 7 | 0 | Verified all 7 rows occurred at `Dubai International Cricket Stadium` (2014); filled unambiguously with `Dubai`. |
| `winner` | 4 | 4 | Cross-checked against `result`: all 4 rows (`id` 301, 546, 571, 11340) have `result = 'no result'`. Kept as `NULL` (never invented). |
| `player_of_match` | 4 | 4 | Same 4 `no result` matches. Kept as `NULL`. |
| `umpire1` | 2 | 2 | Missing in match `5` (2017) and `11413` (2019). Kept as `NULL`. |
| `umpire2` | 2 | 2 | Missing in the same 2 matches (`5`, `11413`). Kept as `NULL`. |
| `umpire3` | 637 | 637 | Only populated primarily in 2018–2019 (119 non-null rows). Kept as `NULL`. |
| All other 12 columns | 0 | 0 | No nulls. |

### `deliveries.csv` (150,460 rows)
| Column | Nulls | Pct | Justification |
|---|---:|---:|---|
| `player_dismissed` | 143,022 | 95.06% | Expected: populated only on the 7,438 wicket deliveries. |
| `dismissal_kind` | 143,022 | 95.06% | Expected: populated only on wicket deliveries. |
| `fielder` | 145,091 | 96.43% | Expected: populated only on `caught` (4,373), `run out` (755), and `stumped` (243) — 5,369 fielding involvements. |
| All other 18 columns | 0 | 0.00% | Zero missing values. |

---

## 4. Key Test Cases & Edge-Case Handling (with Exact Counts)

### Test Case A: Not-Out Innings & Division-by-Zero Protection
- **Innings built:** `9,550` regular batting innings across `2008–2017`.
- **Not-out innings:** `2,135` innings flagged `is_not_out = 1` (included in `Innings Batted`, excluded from `Dismissals`).
- **Retired Hurt handling:** `9` deliveries with `dismissal_kind = 'retired hurt'` are excluded from `Dismissals` (treated as not-out per cricket laws).
- **Zero-dismissal batters:** `26` players across 2008–2017 batted without ever being dismissed; their `batting_avg` is stored as `NULL` (never `Infinity` or `0`).

### Test Case B: Ties in Rank
- **Method:** `RANK()` for standard competition rank (e.g., `1, 2, 2, 4`), `DENSE_RANK()` for gap-free ranks (`1, 2, 2, 3`), and `ROW_NUMBER()` with deterministic tie-breakers (`runs DESC, strike_rate DESC, balls_faced ASC, player_name ASC` for batting; `wickets DESC, economy ASC, bowling_avg ASC, player_name ASC` for bowling).
- **Real ties observed:**
  - **Season Batting (Top 15):** `15` tied rows across seasons (e.g., **2015 Rank 2**: `AM Rahane` and `LMP Simmons` both scored **540 runs**, broken by Strike Rate `130.75` vs `122.45`; **2016 Rank 4**: `G Gambhir` and `S Dhawan` both scored **501 runs**, SR `121.90` vs `116.78`; **2010 Rank 13**: 3-way tie at **356 runs** between `V Sehwag`, `AT Rayudu`, `S Badrinath`).
  - **Season Bowling (Top 15):** `111` tied rows across seasons (e.g., **2008 Rank 2**: `SK Warne` and `S Sreesanth` both took **19 wickets**, broken by Economy `7.77` vs `8.64`; **2010 Rank 2**: 3-way tie at **17 wickets** between `A Kumble`, `A Mishra`, `Harbhajan Singh`).

### Test Case C: Missing Balls Data, Duplicate Keys & Shortened Innings
1. **2018–2019 Ball Data Gap:** `120` matches have `has_ball_data = 0`. All ball-level and player-level KPIs explicitly state **2008–2017** scope.
2. **Duplicate `(match_id, inning, over, ball)` Keys (18 rows / 9 overs) & 1 Full Duplicate Row:**
   - Investigation revealed that `deliveries.csv` has a maximum `ball` value of `9`. In **exactly 9 ten-ball overs** (due to wides/no-balls), the 10th ball wrapped back to `ball = 1` (`match_id` 16, 83, 102, 210, 221, 336, 367, 467, 534).
   - In `match_id = 221, inning = 1, over = 4`, the 1st and 10th deliveries happened to have identical batsman (`SR Tendulkar`), bowler (`PJ Sangwan`), and `1` run — creating `1` apparent exact-duplicate row.
   - **Decision:** Kept all `150,460` rows intact (dropping none), added surrogate PK `delivery_id`, and computed `ball_in_over` (`1..10`) via `cumcount() + 1` per over. Post-fix duplicate keys on `(match_id, inning, over, ball_in_over)` = **`0`**.
3. **Innings Under 20 Overs (`< 120` legal balls):**
   - Out of `1,270` regular innings, `449` had fewer than 120 legal balls. None are falsely flagged as corrupted:
     - `317` were successful 2nd-innings run chases (`win_by_wickets > 0`).
     - `95` ended all-out (`10` wickets).
     - `24` were Duckworth-Lewis shortened (`dl_applied = 1`).
     - `2` were interrupted `no result` matches.
     - `18` remaining cases were pre-reduced rain matches (e.g., 8-over/10-over/16-over/17-over games where `dl_applied = 0`) or 9-wicket endings with an absent-hurt batter (note: categories like `all_out` and `dl_applied` overlap slightly).

### Test Case D: Super Overs
- **`81` deliveries** across **`7` tied matches** have `is_super_over = 1` (`inning` 3 or 4).
- **Decision:** Preserved in `deliveries_cleaned.csv` and `FACT_DELIVERIES` with `is_super_over = 1`, and **excluded** from standard batting/bowling season and career summaries.

### Test Case E: Mixed Date Formats & Substitute Fielders
- **Mixed Dates:** Seasons 2008–2017 use `M/D/YYYY`; 2018–2019 use `D/M/YYYY` or `DD/MM/YY`. Parsed season-aware to ISO `YYYY-MM-DD`.
- **Substitute Fielders:** `50` unique `Name (sub)` values in `fielder` were stripped of `(sub)` before assigning `fielder_id`, while storing `is_substitute_fielder = 1` so fielding stats remain clean without creating duplicate player entities.
- **Official Excel Quirks:** Non-breaking spaces (`\xa0`) and missing spaces (`ViratKohli`, `LasithMalinga`) were normalised during name mapping; `Top_100_bowlers.xlsx` column `BBI` contains `0` for all 100 rows and is ignored.

---

## 5. Standardisation Mapping Tables

### Team Name Mapping (14 Raw → 13 Canonical)
| Raw Team Name | Standardised Team Name | Rationale |
|---|---|---|
| `Rising Pune Supergiants` | `Rising Pune Supergiant` | Spelling standardisation across 2016 (`Supergiants`) and 2017 (`Supergiant`). |
| `Delhi Daredevils` | `Delhi Capitals` | Same franchise renamed prior to 2019 season. |
| `Deccan Chargers` | `Deccan Chargers` | Retained separately (2008–2012 defunct Hyderabad franchise vs. 2013+ Sunrisers Hyderabad). |

### Venue & City Mapping (41 Raw Venues → 33 Canonical)
| Raw Venue Name(s) | Standardised Venue Name | Standardised City |
|---|---|---|
| `Feroz Shah Kotla`, `Feroz Shah Kotla Ground` | `Feroz Shah Kotla` | `Delhi` |
| `M Chinnaswamy Stadium`, `M. Chinnaswamy Stadium` | `M. Chinnaswamy Stadium` | `Bengaluru` (merged `Bangalore`) |
| `MA Chidambaram Stadium, Chepauk`, `M. A. Chidambaram Stadium` | `MA Chidambaram Stadium, Chepauk` | `Chennai` |
| `Punjab Cricket Association Stadium, Mohali`, `Punjab Cricket Association IS Bindra Stadium, Mohali`, `IS Bindra Stadium` | `Punjab Cricket Association IS Bindra Stadium, Mohali` | `Mohali` (merged `Chandigarh`) |
| `Rajiv Gandhi International Stadium, Uppal`, `Rajiv Gandhi Intl. Cricket Stadium` | `Rajiv Gandhi International Stadium, Uppal` | `Hyderabad` |
| `ACA-VDCA Stadium`, `Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium` | `Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium` | `Visakhapatnam` |
| `Subrata Roy Sahara Stadium`, `Maharashtra Cricket Association Stadium` | `Maharashtra Cricket Association Stadium` | `Pune` |
| `Dubai International Cricket Stadium` | `Dubai International Cricket Stadium` | `Dubai` (filled 7 nulls) |
