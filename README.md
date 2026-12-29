# IPL or Cricket Player Performance Dashboard

**Student:** Kamlesh Kumar | **Roll No:** `2500320100602`  
**Programme:** B.Tech 2nd Year, Data Analytics (ABES) — Project No. 21  
**GitHub Repository:** [kamlesh1285/IPL-or-Cricket-Player-Performance-Dashboard](https://github.com/kamlesh1285/IPL-or-Cricket-Player-Performance-Dashboard)

---

## 1. Problem Statement
Evaluate IPL batting, bowling, team, and venue performance from raw match and ball-by-ball Kaggle datasets using an end-to-end **Python → Oracle SQL → Power BI** pipeline. Every KPI adheres strictly to official cricket rules—handling not-out innings, retired-hurt exclusions, super overs, rank ties, duplicate ball-key wrapping, and missing ball-by-ball seasons—and is reconciled against official IPL Top-100 career tables.

---

## 2. Dataset, Sources & Critical Data Limitation

| File (`data/raw/`) | Rows | Coverage / Purpose |
|---|---:|---|
| `matches.csv` | 756 | Match-level records across **2008–2019** (12 seasons) |
| `deliveries.csv` | 150,460 | Ball-by-ball records for **636 matches** across **2008–2017** (10 seasons) |
| `Top_100_batsman.xlsx` | 100 | Official IPL career batting totals through 2019 *(verification only)* |
| `Top_100_bowlers.xlsx` | 100 | Official IPL career bowling totals through 2019 *(verification only; unreliable `BBI` ignored)* |
| `Auction.xlsx` | 56 | 2013–2020 auction sample *(optional exploratory insight only)* |

> **CRITICAL DATA LIMITATION (2008–2017 Ball Data Coverage):**  
> `deliveries.csv` contains ball-by-ball data **only for seasons 2008–2017 (636 of 756 matches)**. All **120 matches in 2018 and 2019** have **zero delivery records** (`has_ball_data = 0`).  
> - Match-level analyses (results, win %, toss impact, Player of the Match) use **all 2008–2019 matches (756)**.  
> - Ball-level and player KPI analyses strictly report **2008–2017** coverage.  
> - The pipeline is generic: dropping a newer `deliveries.csv` covering 2018–2020 into `data/raw/` and re-running `python/clean_data.py` updates all outputs automatically.

---

## 3. Tech Stack
- **Python 3.14:** `pandas`, `numpy`, `matplotlib`, `seaborn`, `openpyxl`, `oracledb`, `sqlalchemy`, `jupyter`
- **Oracle SQL:** Star schema DDL, `oracledb` batch loader, analytical window-function queries, and reusable views (tested via `gvenzl/oracle-xe` Docker target)
- **Power BI Desktop:** Star-schema relationships, DAX measures (`DIVIDE`, `USERELATIONSHIP`, `RANKX`), disconnected comparison slicers, and drill-down hierarchies

---

## 4. Folder Structure

```text
IPL-or-Cricket-Player-Performance-Dashboard/
├── data/
│   ├── raw/                     # Untouched Kaggle CSVs & official Excel files
│   └── cleaned/                 # 11 star-schema & aggregated CSVs + cleaning_summary.json
├── diagrams/
│   ├── star_schema.mmd          # Mermaid ER diagram source
│   ├── star_schema.png          # High-res star schema diagram
│   └── star_schema.svg          # Vector star schema diagram
├── docs/
│   ├── Column_Mapping.md        # Raw file profiling & column mapping
│   ├── Data_Quality_Report.md   # Nulls, duplicates, coverage & edge-case counts
│   ├── Demo_Video_Script.md     # 4.5-minute presentation script
│   ├── Insights_Summary.md      # 9 data-backed insights & recommendations
│   ├── Problem_Statement_and_KPIs.md
│   └── Verification.md          # Cross-tool & official Top-100 reconciliation
├── notebooks/
│   └── 01_cleaning_eda.ipynb    # Executed cleaning & EDA notebook
├── powerbi/
│   ├── PowerBI_Build_Guide.md   # Step-by-step DAX, model & page guide
│   └── IPL_Player_Performance_Dashboard.pbix  # (Created in Power BI Desktop on Windows)
├── python/
│   ├── profile_raw.py           # Raw file profiler
│   ├── clean_data.py            # Generic cleaning & star-schema builder
│   ├── eda_charts.py            # Generates 7 charts in reports/charts/
│   ├── load_to_oracle.py        # oracledb batch loader
│   └── verify_players.py        # Pandas vs SQL vs Manual KPI verification
├── reports/charts/              # 7 EDA PNG charts
├── sql/
│   ├── 01_ddl.sql               # Oracle CREATE TABLE, PK/FK, CHECK, indexes
│   ├── 02_load.sql              # Load instructions & reconciliation queries
│   ├── 03_queries.sql           # 9 analytical Oracle SQL queries
│   └── 04_views.sql             # 5 Oracle reporting views
├── demo_video/                  # Demo video recording location
├── requirements.txt
└── README.md
```

---

## 5. How to Run

### A. Python Setup & Cleaning Pipeline
```bash
cd ~/Desktop/IPL-or-Cricket-Player-Performance-Dashboard
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

python python/profile_raw.py
python python/clean_data.py
python python/eda_charts.py
python python/verify_players.py
```

### B. Oracle Database (Docker XE) Setup & Load
If Oracle Database is not installed locally, start **Oracle XE in Docker**:
```bash
# 1. Start Docker Desktop on macOS, then pull & run Oracle XE:
docker run -d --name oracle-xe \
  -p 1521:1521 \
  -e ORACLE_PASSWORD=YourStrongPassword123 \
  gvenzl/oracle-xe:21-slim

# 2. Wait ~30-60s until healthy:
docker logs -f oracle-xe

# 3. Set credentials (never hardcoded) and run DDL + batch load:
export ORACLE_USER="system"
export ORACLE_PASSWORD="YourStrongPassword123"
export ORACLE_DSN="localhost:1521/XEPDB1"

python python/load_to_oracle.py --run-ddl --batch-size 5000
```
Then run `sql/02_load.sql`, `sql/03_queries.sql`, and `sql/04_views.sql` in SQLcl / SQL Developer / `docker exec -i oracle-xe sqlplus system/YourStrongPassword123@XEPDB1`.

### C. Power BI Dashboard
Power BI Desktop runs on Windows. Follow [powerbi/PowerBI_Build_Guide.md](powerbi/PowerBI_Build_Guide.md) to import `data/cleaned/*.csv` (or Oracle views), add the `_Measures` DAX table and disconnected comparison slicers, and save the `.pbix` file at `powerbi/IPL_Player_Performance_Dashboard.pbix`.

---

## 6. KPI Definitions (Summary)
Full formulas and SQL/pandas column logic are in [docs/Problem_Statement_and_KPIs.md](docs/Problem_Statement_and_KPIs.md):
- **Batting:** `Runs = SUM(batsman_runs)`, `Balls Faced = count(wide_runs = 0)`, `Dismissals` excludes `retired hurt`, `Batting Average = Runs / Dismissals` (`NULL` when `Dismissals = 0`), `Strike Rate = (Runs / Balls Faced) * 100`.
- **Bowling:** `Legal Balls = count(wide_runs = 0 AND noball_runs = 0)`, `Overs = Legal Balls / 6`, `Runs Conceded = total_runs - bye_runs - legbye_runs - penalty_runs`, `Wickets` excludes `run out`, `retired hurt`, `obstructing the field`, `Economy = Runs Conceded / Overs`.

---

## 7. Key Test-Case Handling
- **Not-out innings:** `2,135` not-out innings flagged across `9,550` regular batting innings; `9` `retired hurt` deliveries excluded from dismissals; `26` batters with `0` dismissals receive `NULL` Batting Average.
- **Ties in rank:** Both `RANK()` and `DENSE_RANK()` computed with deterministic tie-breakers (`runs DESC, strike_rate DESC, balls_faced ASC, player_name ASC`). Real ties identified (e.g., 2015 Rank 2: `AM Rahane` & `LMP Simmons` at `540` runs; 2010 Rank 13: 3-way tie at `356` runs).
- **Missing balls data & duplicate keys:** `120` matches in 2018–2019 flagged `has_ball_data = 0`. Investigation of `18` rows sharing `(match_id, inning, over, ball)` and `1` exact duplicate row revealed `ball` wrapped back to `1` on the 10th delivery of 9 ten-ball overs; all `150,460` rows were preserved and given `ball_in_over` (`1..10`). All `449` innings under 20 overs were audited and verified as legitimate chases, all-outs, D/L games, or rain-reduced fixtures.
- **Super overs:** `81` super-over balls across `7` matches remain flagged `is_super_over = 1` and are excluded from standard season KPIs.

---

## 8. Verification Summary
Verified 5 primary active players (`V Kohli`, `RG Sharma`, `SK Raina`, `SL Malinga`, `Harbhajan Singh`) plus 4 pre-2018 retired benchmarks (`MEK Hussey`, `V Sehwag`, `Z Khan`, `A Kumble`) in [docs/Verification.md](docs/Verification.md):
- **Pandas == SQL == Manual trace:** 100% agreement across all metrics.
- **Retired benchmarks:** `MEK Hussey` matches official IPL figures identically (`58` inns, `7` NO, `1,977` runs, `38.76` avg, `122.64` SR); `Z Khan` (`102` wkts, `2,782` runs, `366.4` ov) and `A Kumble` (`45` wkts, `1,058` runs, `160.5` ov) match to the exact ball and wicket.
- **Active sample players:** Computed totals are lower than official career totals strictly because `deliveries.csv` stops at 2017 (`2018–2019` missing).

---

## 9. Key Findings & Visualisations
See [docs/Insights_Summary.md](docs/Insights_Summary.md) for all 9 insights:
- **Death overs (16–20)** produce **9.68 runs/over** and **0.513 wickets/over**, vs **7.52** in Powerplay.
- **Not-out boost:** `MS Dhoni` (`49` NO) jumps from **24.90** (`Runs/Inns`) to **37.87** true Batting Average (`+12.97`).
- **Toss decision (2008–2019):** Teams choosing to **field first** won **56.30%** (`259/460`) vs **45.89%** (`134/292`) batting first.

### Star Schema & EDA Charts
- [Star Schema Diagram](diagrams/star_schema.png)
- [Ball Data Coverage by Season](reports/charts/01_ball_data_coverage_by_season.png)
- [Top 10 Batters (2008–2017)](reports/charts/02_top10_batters_runs_sr.png)
- [Top 10 Bowlers (2008–2017)](reports/charts/03_top10_bowlers_wickets_econ.png)

### Power BI Dashboard Previews & Final Submission Report
- [Final Submission Report (PDF)](reports/IPL_Player_Performance_Dashboard_Final_Submission.pdf)
- [Page 1 — Overview](reports/charts/powerbi_page1_overview.png)
- [Page 2 — Player Cards](reports/charts/powerbi_page2_player_cards.png)
- [Page 3 — Top Performers by Season](reports/charts/powerbi_page3_top_performers.png)
- [Page 4 — Player Comparison](reports/charts/powerbi_page4_comparison.png)
- [Page 5 — Team & Venue View](reports/charts/powerbi_page5_team_venue.png)
