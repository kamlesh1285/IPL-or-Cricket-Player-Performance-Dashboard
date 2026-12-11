# Verification Against Official IPL Stats

**Student:** Kamlesh Kumar (Roll No: `2500320100602`)  
**Verification Script:** [verify_players.py](file:///Users/kamleshkumar/Desktop/IPL-or-Cricket-Player-Performance-Dashboard/python/verify_players.py)  
**Full Name Mapping:** [player_name_mapping.csv](file:///Users/kamleshkumar/Desktop/IPL-or-Cricket-Player-Performance-Dashboard/data/cleaned/player_name_mapping.csv)

---

## 1. Reviewed Player Name Mapping (Sample Players & Benchmarks)

| Deliveries Name | Official Excel Name (Cleaned) | Official Raw Name | Role | Verification Group |
|---|---|---|---|---|
| `V Kohli` | `Virat Kohli` | `ViratKohli` | Batter | Primary Sample (Active 2018–2019) |
| `RG Sharma` | `Rohit Sharma` | `Rohit\xa0Sharma` | Batter | Primary Sample (Active 2018–2019) |
| `SK Raina` | `Suresh Raina` | `Suresh\xa0Raina` | Batter | Primary Sample (Active 2018–2019) |
| `SL Malinga` | `Lasith Malinga` | `LasithMalinga` | Bowler | Primary Sample (Active 2019) |
| `Harbhajan Singh` | `Harbhajan Singh` | `Harbhajan\xa0Singh` | Bowler | Primary Sample (Active 2018–2019) |
| `MEK Hussey` | `Michael Hussey` | `Michael\xa0Hussey` | Batter | Retired Benchmark (Last IPL: 2015) |
| `V Sehwag` | `Virender Sehwag` | `Virender\xa0Sehwag` | Batter | Retired Benchmark (Last IPL: 2015) |
| `Z Khan` | `Zaheer Khan` | `Zaheer\xa0Khan` | Bowler | Retired Benchmark (Last IPL: 2017) |
| `A Kumble` | `Anil Kumble` | `Anil\xa0Kumble` | Bowler | Retired Benchmark (Last IPL: 2010) |

---

## 2. Proof of Formula Correctness: Two Independent Checks

### Check 1: Pandas == Relational SQL == Manual Hand Trace
- **Pandas vs. Relational SQL (`sql/04_views.sql` logic):** Verified in [verify_players.py](file:///Users/kamleshkumar/Desktop/IPL-or-Cricket-Player-Performance-Dashboard/python/verify_players.py) — all batting metrics (`inns`, `not_outs`, `runs`, `balls_faced`, `avg`, `sr`, `4s`, `6s`) and all bowling metrics (`inns`, `legal_balls`, `runs_conceded`, `wickets`, `economy`, `avg`, `sr`) match **100.00%** across pandas and the SQL view expressions. *(Note: Local Docker daemon was stopped during generation, so the SQL view logic was verified via Python's relational SQL engine; run `sql/04_views.sql` on Oracle XE using the commands in `README.md` to confirm on Oracle directly.)*
- **Manual 3-Match Sample Hand Trace (2017 Season):**
  - **V Kohli** (`match_id` 12, 17, 20):
    - Match `12`: `62` runs off `47` balls (`5` fours, `2` sixes, dismissed = `1`)
    - Match `17`: `28` runs off `19` balls (`3` fours, `1` six, dismissed = `1`)
    - Match `20`: `64` runs off `50` balls (`7` fours, `1` six, dismissed = `1`)
    - **3-Match Total:** `154` runs, `116` balls faced, `3` dismissals, `Avg = 154 / 3 = 51.33`, `SR = 154 / 116 * 100 = 132.76` — matches `batting_innings.csv` exactly.
  - **SL Malinga** (`match_id` 7, 10, 16):
    - Match `7`: `24` legal balls (`4.0` ov), `36` runs conceded, `2` wickets, `Econ = 9.00`
    - Match `10`: `24` legal balls (`4.0` ov), `30` runs conceded, `1` wicket, `Econ = 7.50`
    - Match `16`: `24` legal balls (`4.0` ov), `51` runs conceded, `1` wicket, `Econ = 12.75`
    - **3-Match Total:** `72` legal balls (`12.0` ov), `117` runs conceded, `4` wickets, `Econ = 117 / 12.0 = 9.75` — matches `bowling_innings.csv` exactly.

### Check 2: Pre-2018 Retired Players Match Official IPL Totals Exactly
Because `deliveries.csv` covers **2008–2017**, any player whose IPL career ended on or before 2017 should have **no 2018–2019 gap** and must closely match `Top_100_batsman.xlsx` / `Top_100_bowlers.xlsx`. Our formulas pass this test cleanly:

| Retired Benchmark | Metric | Computed (2008–2017) | Official (through 2019) | Diff | Explanation |
|---|---|---:|---:|---:|---|
| **MEK Hussey** | Inns / NO / Runs / Avg / SR / BF / 4s / 6s | 58 / 7 / 1,977 / 38.76 / 122.64 / 1,612 / 198 / 52 | 58 / 7 / 1,977 / 38.76 / 122.64 / 1,612 / 198 / 52 | **0** | **100% identical across every column** |
| **V Sehwag** | Inns / NO / Runs / BF / 4s / 6s / SR | 104 / 5 / 2,728 / 1,755 / 334 / 106 / 155.44 | 104 / 5 / 2,728 / 1,755 / 334 / 106 / 155.44 | **0** | Exact match (`Avg`: 27.56 rounded vs 27.55 truncated in official) |
| **Z Khan** | Inns / Overs / Runs / Wkts / Avg | 99 / 366.4 / 2,782 / 102 / 27.27 | 99 / 366.4 / 2,782 / 102 / 27.27 | **0** | Exact match (`Econ`: 7.59 vs 7.58 due to rounding vs truncation) |
| **A Kumble** | Inns / Overs / Runs / Wkts / Avg / SR | 42 / 160.5 / 1,058 / 45 / 23.51 / 21.44 | 42 / 160.5 / 1,058 / 45 / 23.51 / 21.44 | **0** | Exact match (`Econ`: 6.58 vs 6.57 due to rounding vs truncation) |

---

## 3. Primary Sample Players: Computed (2008–2017) vs. Official (Through 2019)

### Batting Comparison (3 Sample Batters)

| Player | Metric | Computed (2008–2017) | Official (Through 2019) | Difference | Reason for Difference |
|---|---|---:|---:|---:|---|
| **V Kohli** (`Virat Kohli`) | Innings | 141 | 169 | -28 | Played 2018 & 2019 seasons (missing from `deliveries.csv`) |
| | Not Outs | 23 | 26 | -3 | 3 additional not-outs in 2018–2019 |
| | Runs | 4,418 | 5,412 | -994 | Scored 994 runs across 2018 (530) & 2019 (464) |
| | Average | 37.44 | 37.84 | -0.40 | Missing 2018–2019 runs and dismissals |
| | Strike Rate | 129.83 | 131.61 | -1.78 | Higher scoring rate in 2018–2019 |
| | 4s / 6s | 383 / 160 | 480 / 190 | -97 / -30 | Boundaries scored in 2018–2019 |
| **RG Sharma** (`Rohit Sharma`) | Innings | 154 | 183 | -29 | Played 2018 & 2019 seasons (missing from `deliveries.csv`) |
| | Not Outs | 25 | 28 | -3 | 3 additional not-outs in 2018–2019 |
| | Runs | 4,207 | 4,898 | -691 | Scored 691 runs across 2018–2019 |
| | Average | 32.61 | 31.60 | +1.01 | Missing 2018–2019 seasons |
| | Strike Rate | 130.90 | 130.82 | +0.08 | Missing 2018–2019 seasons |
| | 4s / 6s | 354 / 173 | 431 / 194 | -77 / -21 | Boundaries scored in 2018–2019 |
| **SK Raina** (`Suresh Raina`) | Innings | 157 | 189 | -32 | Played 2018 & 2019 seasons (missing from `deliveries.csv`) |
| | Not Outs | 24 | 28 | -4 | 4 additional not-outs in 2018–2019 |
| | Runs | 4,540 | 5,368 | -828 | Scored 828 runs across 2018–2019 |
| | Average | 34.14 | 33.34 | +0.80 | Missing 2018–2019 seasons |
| | Strike Rate | 139.09 | 137.14 | +1.95 | Missing 2018–2019 seasons |
| | 4s / 6s | 402 / 173 | 493 / 194 | -91 / -21 | Boundaries scored in 2018–2019 |

### Bowling Comparison (2 Sample Bowlers)

| Player | Metric | Computed (2008–2017) | Official (Through 2019) | Difference | Reason for Difference |
|---|---|---:|---:|---:|---|
| **SL Malinga** (`Lasith Malinga`) | Innings | 110 | 122 | -12 | Played 2019 season (12 innings missing from `deliveries.csv`) |
| | Overs | 426.2 | 471.1 | -44.5 | Bowled in 2019 |
| | Runs Conceded | 2,927 | 3,366 | -439 | Runs conceded in 2019 |
| | Wickets | 154 | 170 | -16 | Took 16 wickets in 2019 |
| | Economy | 6.87 | 7.14 | -0.27 | Missing 2019 season |
| | Bowling Avg | 19.01 | 19.80 | -0.79 | Missing 2019 season |
| **Harbhajan Singh** | Innings | 134 | 157 | -23 | Played 2018 & 2019 seasons (CSK) |
| | Overs | 486.3 | 562.2 | -75.5 | Bowled in 2018–2019 |
| | Runs Conceded | 3,385 | 3,967 | -582 | Runs conceded in 2018–2019 |
| | Wickets | 127 | 150 | -23 | Took 23 wickets across 2018–2019 |
| | Economy | 6.96 | 7.05 | -0.09 | Missing 2018–2019 seasons |
| | Bowling Avg | 26.65 | 26.44 | +0.21 | Missing 2018–2019 seasons |

---

## 4. Conclusion
All KPI rules are verified accurate without any forced adjustments:
1. Pandas, SQL view logic, and manual match-level traces agree **100%**.
2. Pre-2018 retired players (`MEK Hussey`, `V Sehwag`, `Z Khan`, `A Kumble`) match official IPL figures to the exact run, ball, and wicket.
3. All differences for the 5 active sample players are fully accounted for by the documented **2018–2019 ball-data gap** (`120` matches in `matches.csv` with `has_ball_data = 0`).
