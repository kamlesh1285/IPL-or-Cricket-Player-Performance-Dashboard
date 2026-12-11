# Power BI Desktop Build Guide

**Project:** IPL or Cricket Player Performance Dashboard  
**Student:** Kamlesh Kumar (Roll No: `2500320100602`)  
**Target Output File:** `powerbi/IPL_Player_Performance_Dashboard.pbix`  
**Mandatory Coverage Note (Place on Every Page):** `"Ball-by-ball data covers seasons 2008-2017"`

> **Note:** Power BI Desktop is a Windows-only application, so `.pbix` files cannot be compiled programmatically on macOS. All cleaned star-schema tables (`data/cleaned/*.csv`) and Oracle views (`sql/04_views.sql`) are pre-built and ready for one-click import using the steps below.

---

## Step 1: Import Data into Power BI Desktop

You can import either the **Cleaned CSVs** (`data/cleaned/`) or **Oracle Database views** (`sql/04_views.sql`). Importing the CSVs is fastest for offline/viva demos:

1. Open **Power BI Desktop** → **Get Data** → **Text/CSV** (repeat or use **Folder** connector on `data/cleaned/`).
2. Load these tables:
   - `matches_cleaned.csv` → rename query to **`DIM_MATCH`**
   - `deliveries_cleaned.csv` → rename query to **`FACT_DELIVERIES`**
   - `batting_innings.csv` → rename query to **`FACT_BATTING_INNINGS`**
   - `bowling_innings.csv` → rename query to **`FACT_BOWLING_INNINGS`**
   - `dim_player.csv` → rename query to **`DIM_PLAYER`**
   - `dim_team.csv` → rename query to **`DIM_TEAM`**
   - `dim_venue.csv` → rename query to **`DIM_VENUE`**
   - `dim_season.csv` → rename query to **`DIM_SEASON`**
3. In **Power Query Editor**, verify column data types:
   - `DIM_MATCH[match_date]`: **Date**
   - `season`, `match_id`, `player_id`, `team_id`, `venue_id`, `over`, `ball_in_over`, all `*_runs`, `is_*`: **Whole Number**
   - `strike_rate`, `economy`, `bowling_avg`, `bowling_sr`, `overs_decimal`: **Decimal Number**
   - Click **Close & Apply**.

### Create Disconnected Slicer Tables (for Page 4: Player Comparison)
In **Modeling** → **New Table**:
```dax
Player_Select_A = DISTINCT(SELECTCOLUMNS(DIM_PLAYER, "Player A", DIM_PLAYER[player_name]))
```
```dax
Player_Select_B = DISTINCT(SELECTCOLUMNS(DIM_PLAYER, "Player B", DIM_PLAYER[player_name]))
```
Leave **both** tables **disconnected** (no relationship lines to `DIM_PLAYER` or fact tables).

---

## Step 2: Configure Star-Schema Relationships (Model View)

Create the following **Many-to-One (`*:1`), Single-direction** relationships:

| From Table (Fact / Bridge) | To Table (Dimension) | Join Columns | Active? |
|---|---|---|---|
| `DIM_MATCH[season]` | `DIM_SEASON[season]` | `season` | Yes |
| `DIM_MATCH[venue_id]` | `DIM_VENUE[venue_id]` | `venue_id` | Yes |
| `DIM_MATCH[team1_id]` | `DIM_TEAM[team_id]` | `team_id` | Yes |
| `DIM_MATCH[winner_id]` | `DIM_TEAM[team_id]` | `team_id` | No (use `USERELATIONSHIP`) |
| `FACT_DELIVERIES[match_id]` | `DIM_MATCH[match_id]` | `match_id` | Yes |
| `FACT_DELIVERIES[batsman_id]` | `DIM_PLAYER[player_id]` | `player_id` | Yes |
| `FACT_DELIVERIES[bowler_id]` | `DIM_PLAYER[player_id]` | `player_id` | No (use `USERELATIONSHIP` in bowling measures) |
| `FACT_DELIVERIES[batting_team_id]` | `DIM_TEAM[team_id]` | `team_id` | No |
| `FACT_BATTING_INNINGS[match_id]` | `DIM_MATCH[match_id]` | `match_id` | Yes |
| `FACT_BATTING_INNINGS[player_id]` | `DIM_PLAYER[player_id]` | `player_id` | Yes |
| `FACT_BOWLING_INNINGS[match_id]` | `DIM_MATCH[match_id]` | `match_id` | Yes |
| `FACT_BOWLING_INNINGS[player_id]` | `DIM_PLAYER[player_id]` | `player_id` | No (use `USERELATIONSHIP` in bowling measures) |

> **Tip for Drill-Down Hierarchy:** Right-click `DIM_MATCH` or `FACT_DELIVERIES` → **Create Hierarchy**:
> 1. **Season → Match → Over Hierarchy:** `season` → `match_id` → `over`
> 2. **Team → Player Hierarchy:** `batting_team` → `player_name`

---

## Step 3: Create DAX Measures Table (`_Measures`)

Create a blank table via **Home → Enter Data** named `_Measures` and add every KPI below:

### Batting Measures (Regular Innings: `is_super_over = 0`)
```dax
Total Runs =
CALCULATE(
    SUM(FACT_DELIVERIES[batsman_runs]),
    FACT_DELIVERIES[is_super_over] = 0
)

Balls Faced =
CALCULATE(
    COUNTROWS(FACT_DELIVERIES),
    FACT_DELIVERIES[is_super_over] = 0,
    FACT_DELIVERIES[wide_runs] = 0
)

Innings Batted =
COUNTROWS(FACT_BATTING_INNINGS)

Dismissals =
CALCULATE(
    SUM(FACT_BATTING_INNINGS[is_dismissed])
)

Not Outs =
[Innings Batted] - [Dismissals]

Batting Average =
DIVIDE([Total Runs], [Dismissals], BLANK())

Strike Rate =
DIVIDE([Total Runs] * 100, [Balls Faced], BLANK())

4s =
CALCULATE(
    COUNTROWS(FACT_DELIVERIES),
    FACT_DELIVERIES[is_super_over] = 0,
    FACT_DELIVERIES[batsman_runs] = 4
)

6s =
CALCULATE(
    COUNTROWS(FACT_DELIVERIES),
    FACT_DELIVERIES[is_super_over] = 0,
    FACT_DELIVERIES[batsman_runs] = 6
)

Highest Score =
MAX(FACT_BATTING_INNINGS[runs])
```

### Bowling Measures (Using `USERELATIONSHIP` on `bowler_id`)
```dax
Runs Conceded =
CALCULATE(
    SUM(FACT_DELIVERIES[bowler_runs_conceded]),
    FACT_DELIVERIES[is_super_over] = 0,
    USERELATIONSHIP(FACT_DELIVERIES[bowler_id], DIM_PLAYER[player_id])
)

Legal Balls =
CALCULATE(
    COUNTROWS(FACT_DELIVERIES),
    FACT_DELIVERIES[is_super_over] = 0,
    FACT_DELIVERIES[wide_runs] = 0,
    FACT_DELIVERIES[noball_runs] = 0,
    USERELATIONSHIP(FACT_DELIVERIES[bowler_id], DIM_PLAYER[player_id])
)

Overs Bowled =
DIVIDE([Legal Balls], 6, BLANK())

Wickets =
CALCULATE(
    SUM(FACT_DELIVERIES[is_bowler_wicket]),
    FACT_DELIVERIES[is_super_over] = 0,
    USERELATIONSHIP(FACT_DELIVERIES[bowler_id], DIM_PLAYER[player_id])
)

Economy =
DIVIDE([Runs Conceded], [Overs Bowled], BLANK())

Bowling Average =
DIVIDE([Runs Conceded], [Wickets], BLANK())

Bowling Strike Rate =
DIVIDE([Legal Balls], [Wickets], BLANK())
```

### Match & Season Ranking Measures
```dax
Total Matches = DISTINCTCOUNT(DIM_MATCH[match_id])

Matches With Ball Data =
CALCULATE(DISTINCTCOUNT(DIM_MATCH[match_id]), DIM_MATCH[has_ball_data] = 1)

Team Wins =
CALCULATE(
    COUNTROWS(DIM_MATCH),
    DIM_MATCH[is_completed_match] = 1,
    USERELATIONSHIP(DIM_MATCH[winner_id], DIM_TEAM[team_id])
)

Season Batting Rank =
RANKX(ALLSELECTED(DIM_PLAYER[player_name]), [Total Runs], , DESC, SKIP)

Season Batting Dense Rank =
RANKX(ALLSELECTED(DIM_PLAYER[player_name]), [Total Runs], , DESC, DENSE)

Season Bowling Rank =
RANKX(ALLSELECTED(DIM_PLAYER[player_name]), [Wickets], , DESC, SKIP)
```

### Player Comparison Measures (for Page 4 Disconnected Slicers)
```dax
Player A Runs =
VAR SelectedA = SELECTEDVALUE(Player_Select_A[Player A])
RETURN CALCULATE([Total Runs], DIM_PLAYER[player_name] = SelectedA)

Player B Runs =
VAR SelectedB = SELECTEDVALUE(Player_Select_B[Player B])
RETURN CALCULATE([Total Runs], DIM_PLAYER[player_name] = SelectedB)

Player A Avg =
VAR SelectedA = SELECTEDVALUE(Player_Select_A[Player A])
RETURN CALCULATE([Batting Average], DIM_PLAYER[player_name] = SelectedA)

Player B Avg =
VAR SelectedB = SELECTEDVALUE(Player_Select_B[Player B])
RETURN CALCULATE([Batting Average], DIM_PLAYER[player_name] = SelectedB)

Player A SR =
VAR SelectedA = SELECTEDVALUE(Player_Select_A[Player A])
RETURN CALCULATE([Strike Rate], DIM_PLAYER[player_name] = SelectedA)

Player B SR =
VAR SelectedB = SELECTEDVALUE(Player_Select_B[Player B])
RETURN CALCULATE([Strike Rate], DIM_PLAYER[player_name] = SelectedB)

Player A Wickets =
VAR SelectedA = SELECTEDVALUE(Player_Select_A[Player A])
RETURN CALCULATE([Wickets], DIM_PLAYER[player_name] = SelectedA)

Player B Wickets =
VAR SelectedB = SELECTEDVALUE(Player_Select_B[Player B])
RETURN CALCULATE([Wickets], DIM_PLAYER[player_name] = SelectedB)

Player A Economy =
VAR SelectedA = SELECTEDVALUE(Player_Select_A[Player A])
RETURN CALCULATE([Economy], DIM_PLAYER[player_name] = SelectedA)

Player B Economy =
VAR SelectedB = SELECTEDVALUE(Player_Select_B[Player B])
RETURN CALCULATE([Economy], DIM_PLAYER[player_name] = SelectedB)
```

---

## Step 4: Build the 5 Required Dashboard Pages

**Mandatory Header Banner on EVERY Page:** Add a Text Box at the top/footer of all 5 pages:  
> `"Ball-by-ball data covers seasons 2008-2017"`

**Global Slicers (Sync across Pages 1–3 & 5 via View → Sync Slicers):**
- `DIM_SEASON[season]` (Dropdown / Tile)
- `DIM_TEAM[team_name]` (Dropdown)
- `DIM_VENUE[venue_name]` (Dropdown)
- `DIM_PLAYER[player_name]` (Searchable Dropdown on Page 2)

### Page 1: Overview
- **Top KPI Cards:** `Total Matches` (756, 2008–2019), `Matches With Ball Data` (636, 2008–2017), `Total Runs`, `Wickets`, `4s`, `6s`.
- **Stacked Column Chart (Coverage):** `DIM_SEASON[season]` on X-axis; count of `has_ball_data = 1` vs `has_ball_data = 0` to highlight the 2018–2019 ball-data gap.
- **Line & Clustered Column Chart (Season Trend):** `season` on X-axis; `Total Runs` (bars) & `Strike Rate` (line), with drill-down hierarchy `Season > Match > Over`.
- **Phase Breakdown Bar Chart:** `FACT_DELIVERIES[match_phase]` (`Powerplay 1-6`, `Middle 7-15`, `Death 16-20`) vs Run Rate (`DIVIDE(SUM(total_runs) * 6, [Legal Balls])`).

### Page 2: Player Cards
- **Single-Select Player Slicer:** `DIM_PLAYER[player_name]` (search enabled) + `Season` slicer.
- **Batting Card Group:** `Innings Batted`, `Not Outs`, `Total Runs`, `Highest Score`, `Batting Average`, `Strike Rate`, `4s`, `6s`.
- **Bowling Card Group:** `Overs Bowled`, `Runs Conceded`, `Wickets`, `Economy`, `Bowling Average`, `Bowling Strike Rate`.
- **Season-by-Season Sparkline / Column Chart:** `season` vs `Total Runs` and `Wickets` for the selected player.
- **Match-Level Drill-Through / Table:** `match_id`, `match_date`, `venue_name`, `runs`, `balls_faced`, `wickets` (drill-down `Season > Match > Over`).

### Page 3: Top Performers by Season
- **Season Slicer:** Single-select or multi-select `DIM_SEASON[season]`.
- **Top 10 Batters Table & Bar Chart:** `player_name`, `Season Batting Rank` (`RANK`), `Season Batting Dense Rank` (`DENSE_RANK`), `Total Runs`, `Batting Average`, `Strike Rate`, `4s`, `6s`. Use Visual-level filter `Season Batting Rank <= 10` (note: ties like 2015 Rank 2 `AM Rahane` & `LMP Simmons` at 540 runs appear naturally!).
- **Top 10 Bowlers Table & Bar Chart:** `player_name`, `Season Bowling Rank`, `Wickets`, `Overs Bowled`, `Economy`, `Bowling Average`. Filter `Season Bowling Rank <= 10`.

### Page 4: Player Comparison
- **Two Disconnected Slicers:** `Player_Select_A[Player A]` on the left, `Player_Select_B[Player B]` on the right (e.g., `V Kohli` vs `RG Sharma`, or `V Kohli` vs `SK Raina`).
- **Side-by-Side KPI Cards:**
  - Left cards: `Player A Runs`, `Player A Avg`, `Player A SR`, `Player A Wickets`, `Player A Economy`.
  - Right cards: `Player B Runs`, `Player B Avg`, `Player B SR`, `Player B Wickets`, `Player B Economy`.
- **Clustered Column Comparison Chart:** Side-by-side comparison of Runs, Average, Strike Rate, and Season trend lines filtered via `SELECTEDVALUE`.

### Page 5: Team & Venue View
- **Drill-Down Hierarchy Visual:** Matrix / Bar chart with **`Team > Player`** hierarchy (`batting_team` → `player_name`) showing `Total Runs`, `Strike Rate`, `4s`, `6s`.
- **Franchise Win % Chart (2008–2019 Match Data):** `team_name` vs `Team Wins` and Win %.
- **Top Venues Table / Bar Chart:** `DIM_VENUE[venue_name]`, `city`, `Total Matches`, `Total Runs`, Average Match Runs.
- **Toss Decision Impact Donut/Bar:** `toss_decision` (`field` vs `bat`) win rate across 2008–2019.

---

## Step 5: Save & Export
1. Verify all 5 pages carry the note `"Ball-by-ball data covers seasons 2008-2017"`.
2. Save the workbook directly to:  
   `powerbi/IPL_Player_Performance_Dashboard.pbix`
3. Export 1–2 screenshots per page if desired and link them in `README.md`.
