# Demo Video Script (4:30 – 5:00 Minutes)

**Project:** IPL or Cricket Player Performance Dashboard  
**Presenter:** Kamlesh Kumar (Roll No: `2500320100602`, B.Tech 2nd Year Data Analytics, ABES)  
**Save Recording To:** `demo_video/` (e.g., `demo_video/IPL_Dashboard_Demo.mp4`)

---

## [0:00 – 0:40] Introduction & Problem Statement
- **Screen:** Show `README.md` and `docs/Problem_Statement_and_KPIs.md`.
- **Narration:**  
  *"Hello everyone, I am Kamlesh Kumar, Roll Number 2500320100602, B.Tech 2nd Year Data Analytics at ABES. Today I am presenting my project: the IPL Player Performance Dashboard, built using Python, Oracle SQL, and Power BI. The goal is to transform raw ball-by-ball and match-level IPL datasets into verified batting, bowling, and team KPIs—while strictly handling cricket edge cases like not-out innings, super overs, rank ties, and missing ball-by-ball seasons."*

---

## [0:40 – 1:35] Dataset, Critical Data Limitation & Python Cleaning
- **Screen:** Show `reports/charts/01_ball_data_coverage_by_season.png`, `python/clean_data.py`, and `docs/Data_Quality_Report.md`.
- **Narration:**  
  *"Our dataset includes 756 matches across 2008–2019 in `matches.csv` and 150,460 ball records in `deliveries.csv`. During profiling, we uncovered a critical coverage gap: `deliveries.csv` covers 2008–2017 (636 matches), while all 120 matches of 2018 and 2019 have no ball-by-ball data. Rather than hiding this, we added a `has_ball_data` flag on every match and documented the 2008–2017 scope across every chart and dashboard page.*  
  *In Python (`clean_data.py`), we also handled four key edge cases without dropping valid cricket data:*  
  1. *Mixed date formats across seasons and 7 missing cities filled unambiguously from Dubai International Cricket Stadium.*  
  2. *9 ten-ball overs where the raw `ball` column wrapped from 9 back to 1—including 1 apparent duplicate row in Tendulkar's innings—solved by preserving all 150,460 rows and generating `ball_in_over`.*  
  3. *81 super-over balls flagged `is_super_over = 1` and excluded from standard season KPIs.*  
  4. *2,135 not-out innings and 9 retired-hurt dismissals handled so Batting Average divides by Dismissals and returns `NULL` when Dismissals = 0."*

---

## [1:35 – 2:25] Star Schema & Oracle SQL Implementation
- **Screen:** Show `diagrams/star_schema.png`, `sql/01_ddl.sql`, `sql/03_queries.sql`, and `sql/04_views.sql`.
- **Narration:**  
  *"Next, we designed a Star Schema in Oracle SQL (`01_ddl.sql`) with `FACT_DELIVERIES` at ball granularity, `FACT_BATTING_INNINGS` and `FACT_BOWLING_INNINGS`, connected to `DIM_MATCH`, `DIM_PLAYER`, `DIM_TEAM`, `DIM_SEASON`, and `DIM_VENUE`.*  
  *In `03_queries.sql` and `04_views.sql`, we wrote analytical queries using `GROUP BY`, `CASE WHEN`, `NULLIF`, and window functions `RANK()`, `DENSE_RANK()`, and `ROW_NUMBER()` with deterministic tie-breakers—for example, showing the 2015 Rank 2 tie between Rahane and Simmons at 540 runs."*

---

## [2:25 – 3:10] Verification Against Official IPL Stats
- **Screen:** Show `docs/Verification.md` and run `python python/verify_players.py` in terminal.
- **Narration:**  
  *"To prove our formulas are 100% accurate, we verified 5 active sample players—Virat Kohli, Rohit Sharma, Suresh Raina, Lasith Malinga, and Harbhajan Singh—plus retired pre-2018 benchmarks like Michael Hussey, Virender Sehwag, Zaheer Khan, and Anil Kumble against official IPL Top-100 Excel sheets.*  
  *Pandas, SQL, and manual 3-match traces agree 100%. Retired players like Michael Hussey match official totals identically—1,977 runs, average 38.76, strike rate 122.64—proving that the gap for Kohli or Malinga is purely the missing 2018–2019 seasons."*

---

## [3:10 – 4:25] Power BI Dashboard Walkthrough
- **Screen:** Open `powerbi/IPL_Player_Performance_Dashboard.pbix` and click through all 5 pages.
- **Narration:**  
  *"Now let's look at the Power BI dashboard. Notice every page displays the coverage banner: 'Ball-by-ball data covers seasons 2008-2017'.*  
  1. *On **Overview**, we see total matches, ball coverage across seasons, and scoring trends with `Season > Match > Over` drill-down.*  
  2. *On **Player Cards**, selecting any player like `V Kohli` or `SL Malinga` updates both batting and bowling KPI cards dynamically using DAX `DIVIDE` and `USERELATIONSHIP`.*  
  3. *On **Top Performers by Season**, filtering by season displays Top 10 batters and bowlers with `RANK` and `DENSE_RANK` tie handling.*  
  4. *On **Player Comparison**, two disconnected slicer tables let us compare any two players—such as Virat Kohli vs. Rohit Sharma—side by side.*  
  5. *On **Team & Venue**, we can drill down from `Team > Player` and inspect toss impact, showing teams fielding first won 56.3% of completed matches."*

---

## [4:25 – 4:45] Key Insights & Conclusion
- **Screen:** Show `docs/Insights_Summary.md` and GitHub repository.
- **Narration:**  
  *"Key takeaways include the sharp 9.68 runs/over death-overs surge, the +12.97 average boost MS Dhoni gains from not-out innings, and CSK's 60.98% win rate across 2008–2019. All code, SQL scripts, diagrams, documentation, and verification proofs are pushed to GitHub. Thank you!"*
