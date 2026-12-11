# Insights Summary & Recommendations

**Project:** IPL or Cricket Player Performance Dashboard  
**Student:** Kamlesh Kumar (Roll No: `2500320100602`)  
**Data Scope Note:** Match-level insights span **2008–2019** (756 matches); all ball-by-ball player, phase, and scoring-rate insights span **2008–2017** (636 matches, 150,460 balls, regular overs excluding 81 super-over balls) due to missing 2018–2019 delivery records.

---

## Key Data-Backed Insights

### 1. Consistency vs. Explosiveness Among Top Career Batters *(Ball Data: 2008–2017)*
- **Observation:** `SK Raina` leads the 2008–2017 run charts with **4,540 runs** (`Avg 34.14`, `SR 139.09`), followed closely by `V Kohli` (**4,418 runs**, `Avg 37.44`, `SR 129.83`) and `RG Sharma` (**4,207 runs**, `Avg 32.61`, `SR 130.90`). Notably, `DA Warner` combines top-5 volume (**4,014 runs** in just 114 innings) with the highest average (**40.55**) and strike rate (**142.14**) in the top 5.
- **Recommendation:** Scouting and batting-order decisions should pair volume metrics (`Runs`) with `Strike Rate` and `Batting Average` simultaneously rather than ranking batters on runs alone.

### 2. Elite Wicket-Takers Combine Strike Power with Economy *(Ball Data: 2008–2017)*
- **Observation:** `SL Malinga` leads all bowlers across 2008–2017 with **154 wickets** at an exceptional **6.87 economy** and **19.01 bowling average**, well ahead of `A Mishra` (**134 wickets**, `Econ 7.41`) and `Harbhajan Singh` (**127 wickets**, `Econ 6.96`).
- **Recommendation:** Retain/target bowlers whose economy stays below **7.50** while maintaining a sub-25 bowling average, especially for Powerplay and Death overs.

### 3. Historic Single-Season Peaks (Orange & Purple Cap Equivalents) *(Ball Data: 2008–2017)*
- **Observation:** `V Kohli`'s **973 runs** in **2016** (`Avg 81.08`, `SR 152.03`) stands as the highest single-season total by a wide margin (over 240 runs ahead of the next best: `CH Gayle` 733 in 2012 and `MEK Hussey` 733 in 2013). With the ball, `DJ Bravo` (**32 wickets** in **2013**) and `SL Malinga` (**28 wickets** in **2011**, `Econ 5.95`) set the season benchmarks.
- **Recommendation:** Season-level dashboards must track year-over-year outliers separately from multi-year career baselines so one peak season does not distort long-term player valuation.

### 4. Scoring Rate Escalation Over Time *(Ball Data: 2008–2017)*
- **Observation:** Overall IPL run rates climbed from **7.48 runs/over** in **2009** (South Africa conditions) and **7.68** in **2013** up to **8.37** in **2015**, **8.31** in **2016**, and **8.41** in **2017**.
- **Recommendation:** Evaluate batter strike rates and bowler economy rates relative to the **season baseline** rather than an unadjusted 10-year average—a 7.50 economy in 2017 is substantially stronger than 7.50 in 2009.

### 5. Death Overs (16–20) Drive Maximum Scoring and Wicket Risk *(Ball Data: 2008–2017)*
- **Observation:** Across 2008–2017, **Powerplay (overs 1–6)** averages **7.52 runs/over** (`0.242` wickets/over), **Middle overs (7–15)** average **7.56 runs/over** (`0.252` wickets/over), while **Death overs (16–20)** surge to **9.68 runs/over** (+28% higher scoring) alongside **0.513 wickets/over** (more than double the wicket rate of Powerplay/Middle overs).
- **Recommendation:** Franchises should allocate specialist death-over finishers and yorker/slower-ball specialists specifically to overs 16–20, where both run leverage and dismissal probability peak.

### 6. Not-Out Innings Dramatically Shift Middle-Order Averages *(Ball Data: 2008–2017)*
- **Observation:** Comparing naive `Runs / Innings` against true `Batting Average (Runs / Dismissals)` for players with $\ge 50$ innings reveals massive boosts for finishers: `MS Dhoni` (`49` not outs in `143` innings) rises from **24.90** (`Runs/Inns`) to **37.87** (`+12.97` boost); `JP Duminy` (`23` NO in `73` inns) rises from **27.30** to **39.86** (`+12.56`); `BJ Hodge` (`+11.11`) and `DA Miller` (`+11.10`) show the same pattern.
- **Recommendation:** Any analytics model or Power BI card must strictly compute Batting Average over `Dismissals` (with `retired hurt` excluded and `NULL` for 0 dismissals), never over `Innings`.

### 7. Strong "Win Toss, Field First" Advantage *(Match Data: 2008–2019, All 752 Completed Matches)*
- **Observation:** Across all 752 completed IPL matches (2008–2019), the toss winner won **52.26%** of matches (`393 / 752`). However, splitting by decision shows a sharp contrast: teams choosing to **field first** (`460` matches) won **56.30%** of the time (`259 / 460`), whereas teams choosing to **bat first** (`292` matches) won only **45.89%** (`134 / 292`).
- **Recommendation:** Captains should default to **chasing (field first)** under evening dew and target-clarity conditions unless pitch deterioration strongly favours setting a total.

### 8. Franchise Dominance & Venue Scoring Differences *(Match Data: 2008–2019; Venue Runs: 2008–2017)*
- **Observation:** Across 2008–2019 completed matches, `Chennai Super Kings` (**60.98%**, `100/164`) and `Mumbai Indians` (**58.29%**, `109/187`) lead all franchises in win percentage, followed by `Sunrisers Hyderabad` (**53.70%**, `58/108`). At the venue level (2008–2017, min 15 matches), `MA Chidambaram Stadium, Chepauk` (**317.88** runs/match), `IS Bindra Stadium, Mohali` (**315.91**), `Wankhede Stadium` (**315.63**), and `M. Chinnaswamy Stadium` (**311.15**) produced the highest-scoring contests, compared with `Dr DY Patil Sports Academy` (**282.94**).
- **Recommendation:** Use the Team & Venue page in Power BI to adjust batting par-scores and bowling targets by stadium rather than applying a single league-wide par score.

### 9. 2020 Auction Price vs. Historical Runs *(Small-Sample Insight: `Auction.xlsx`, 2020 subset)*
- **Observation (Small Sample):** Among the 2020 auction signings in `Auction.xlsx` who also appear in 2008–2017 ball data, price reflects **all-round / recent-form scarcity** rather than historical 2008–2017 run volume alone: `Pat Cummins` commanded **₹15.50 Cr** despite only **77** runs and **17** wickets in 2008–2017, whereas veteran `Piyush Chawla` (**126** wickets, **515** runs in 2008–2017) went for **₹6.75 Cr**, and `Glenn Maxwell` (**1,228** runs) fetched **₹10.75 Cr**.
- **Caveat:** `Auction.xlsx` contains only 56 rows (with several 2018–2019 debutants like `Sheldon Cottrell` and `Sam Curran` absent from 2008–2017 ball data), so this insight is exploratory and should not be generalised without 2018–2020 ball-by-ball data.
