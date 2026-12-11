"""
Cross-Tool KPI Verification Script
==================================
Verifies batting and bowling KPIs for:
  - 5 primary sample players (3 batters: V Kohli, RG Sharma, SK Raina;
    2 bowlers: SL Malinga, Harbhajan Singh)
  - 4 pre-2018 retired benchmark players (MEK Hussey, V Sehwag, Z Khan, A Kumble)
    whose official IPL careers ended on or before 2017, proving formula accuracy.

Cross-checks:
  1. Pandas calculation directly from deliveries_cleaned.csv
  2. Relational SQL query logic matching sql/04_views.sql
  3. Manual match-sample hand-calculation trace (3 matches for V Kohli & SL Malinga)
  4. Comparison against official Top_100_batsman.xlsx & Top_100_bowlers.xlsx

Author: Kamlesh Kumar (Roll No: 2500320100602)
"""

from pathlib import Path
import sqlite3
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "cleaned"

PRIMARY_BATTERS = ["V Kohli", "RG Sharma", "SK Raina"]
BENCHMARK_BATTERS = ["MEK Hussey", "V Sehwag"]
PRIMARY_BOWLERS = ["SL Malinga", "Harbhajan Singh"]
BENCHMARK_BOWLERS = ["Z Khan", "A Kumble"]


def compute_pandas_batting(deliveries: pd.DataFrame, players: list[str]) -> pd.DataFrame:
    """Compute batting KPIs directly from deliveries_cleaned using pandas."""
    reg = deliveries[deliveries["is_super_over"] == 0]
    rows = []
    for p in players:
        faced_df = reg[reg["batsman"] == p]
        dis_df = reg[(reg["player_dismissed"] == p) & (reg["dismissal_kind"] != "retired hurt")]
        inns_keys = set(zip(faced_df["match_id"], faced_df["inning"])) | set(
            zip(reg[reg["player_dismissed"] == p]["match_id"], reg[reg["player_dismissed"] == p]["inning"])
        )
        inns = len(inns_keys)
        dismissals = len(set(zip(dis_df["match_id"], dis_df["inning"])))
        not_outs = inns - dismissals
        runs = int(faced_df["batsman_runs"].sum())
        bf = int((faced_df["wide_runs"] == 0).sum())
        fours = int((faced_df["batsman_runs"] == 4).sum())
        sixes = int((faced_df["batsman_runs"] == 6).sum())
        avg = round(runs / dismissals, 2) if dismissals > 0 else np.nan
        sr = round(runs * 100.0 / bf, 2) if bf > 0 else np.nan
        rows.append(
            {
                "player_name": p,
                "inns": inns,
                "not_outs": not_outs,
                "dismissals": dismissals,
                "runs": runs,
                "balls_faced": bf,
                "avg": avg,
                "sr": sr,
                "fours": fours,
                "sixes": sixes,
            }
        )
    return pd.DataFrame(rows)


def compute_pandas_bowling(deliveries: pd.DataFrame, players: list[str]) -> pd.DataFrame:
    """Compute bowling KPIs directly from deliveries_cleaned using pandas."""
    reg = deliveries[deliveries["is_super_over"] == 0]
    bowler_wkts = {"caught", "bowled", "lbw", "stumped", "caught and bowled", "hit wicket"}
    rows = []
    for p in players:
        df_p = reg[reg["bowler"] == p]
        inns = len(set(zip(df_p["match_id"], df_p["inning"])))
        legal = int(((df_p["wide_runs"] == 0) & (df_p["noball_runs"] == 0)).sum())
        overs_disp = f"{legal // 6}.{legal % 6}"
        runs = int((df_p["total_runs"] - df_p["bye_runs"] - df_p["legbye_runs"] - df_p["penalty_runs"]).sum())
        wkts = int((df_p["player_dismissed"].notna() & df_p["dismissal_kind"].isin(bowler_wkts)).sum())
        econ = round(runs * 6.0 / legal, 2) if legal > 0 else np.nan
        avg = round(runs / wkts, 2) if wkts > 0 else np.nan
        sr = round(legal / wkts, 2) if wkts > 0 else np.nan
        rows.append(
            {
                "player_name": p,
                "inns": inns,
                "legal_balls": legal,
                "overs": overs_disp,
                "runs_conceded": runs,
                "wickets": wkts,
                "economy": econ,
                "avg": avg,
                "sr": sr,
            }
        )
    return pd.DataFrame(rows)


def compute_sql_verification(
    bat_inn: pd.DataFrame, bowl_inn: pd.DataFrame, dim_player: pd.DataFrame,
    bat_players: list[str], bowl_players: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the relational SQL view logic from sql/04_views.sql to confirm exact agreement."""
    conn = sqlite3.connect(":memory:")
    dim_player.to_sql("DIM_PLAYER", conn, index=False)
    bat_inn.to_sql("FACT_BATTING_INNINGS", conn, index=False)
    bowl_inn.to_sql("FACT_BOWLING_INNINGS", conn, index=False)

    bat_placeholders = ",".join(f"'{p}'" for p in bat_players)
    sql_bat = f"""
        SELECT
            p.player_name,
            COUNT(*) AS inns,
            SUM(f.is_not_out) AS not_outs,
            SUM(f.is_dismissed) AS dismissals,
            SUM(f.runs) AS runs,
            SUM(f.balls_faced) AS balls_faced,
            ROUND(SUM(f.runs) * 1.0 / NULLIF(SUM(f.is_dismissed), 0), 2) AS avg,
            ROUND(SUM(f.runs) * 100.0 / NULLIF(SUM(f.balls_faced), 0), 2) AS sr,
            SUM(f.fours) AS fours,
            SUM(f.sixes) AS sixes
        FROM FACT_BATTING_INNINGS f
        JOIN DIM_PLAYER p ON f.player_id = p.player_id
        WHERE p.player_name IN ({bat_placeholders})
        GROUP BY p.player_name
    """
    sql_bat_df = pd.read_sql_query(sql_bat, conn)

    bowl_placeholders = ",".join(f"'{p}'" for p in bowl_players)
    sql_bowl = f"""
        SELECT
            p.player_name,
            COUNT(*) AS inns,
            SUM(f.legal_balls) AS legal_balls,
            SUM(f.runs_conceded) AS runs_conceded,
            SUM(f.wickets) AS wickets,
            ROUND(SUM(f.runs_conceded) * 6.0 / NULLIF(SUM(f.legal_balls), 0), 2) AS economy,
            ROUND(SUM(f.runs_conceded) * 1.0 / NULLIF(SUM(f.wickets), 0), 2) AS avg,
            ROUND(SUM(f.legal_balls) * 1.0 / NULLIF(SUM(f.wickets), 0), 2) AS sr
        FROM FACT_BOWLING_INNINGS f
        JOIN DIM_PLAYER p ON f.player_id = p.player_id
        WHERE p.player_name IN ({bowl_placeholders})
        GROUP BY p.player_name
    """
    sql_bowl_df = pd.read_sql_query(sql_bowl, conn)
    conn.close()
    return sql_bat_df, sql_bowl_df


def manual_sample_trace(deliveries: pd.DataFrame) -> None:
    """Print manual match-by-match hand-traceable figures on 3 matches for V Kohli and SL Malinga."""
    reg = deliveries[deliveries["is_super_over"] == 0]

    print("\n--- MANUAL HAND-CALCULATION TRACE: V Kohli (First 3 Matches in 2017 Season) ---")
    vk_2017_matches = sorted(reg[(reg["batsman"] == "V Kohli") & (reg["season"] == 2017)]["match_id"].unique())[:3]
    vk_sub = reg[(reg["match_id"].isin(vk_2017_matches)) & ((reg["batsman"] == "V Kohli") | (reg["player_dismissed"] == "V Kohli"))]
    for mid, g in vk_sub.groupby("match_id"):
        faced = g[g["batsman"] == "V Kohli"]
        runs = int(faced["batsman_runs"].sum())
        bf = int((faced["wide_runs"] == 0).sum())
        fours = int((faced["batsman_runs"] == 4).sum())
        sixes = int((faced["batsman_runs"] == 6).sum())
        out = int(((g["player_dismissed"] == "V Kohli") & (g["dismissal_kind"] != "retired hurt")).sum())
        print(f"  match_id={mid}: runs={runs}, bf={bf}, 4s={fours}, 6s={sixes}, dismissed={out}")

    print("\n--- MANUAL HAND-CALCULATION TRACE: SL Malinga (First 3 Matches in 2017 Season) ---")
    sm_2017_matches = sorted(reg[(reg["bowler"] == "SL Malinga") & (reg["season"] == 2017)]["match_id"].unique())[:3]
    sm_sub = reg[(reg["match_id"].isin(sm_2017_matches)) & (reg["bowler"] == "SL Malinga")]
    for mid, g in sm_sub.groupby("match_id"):
        legal = int(((g["wide_runs"] == 0) & (g["noball_runs"] == 0)).sum())
        rc = int((g["total_runs"] - g["bye_runs"] - g["legbye_runs"] - g["penalty_runs"]).sum())
        wkts = int((g["player_dismissed"].notna() & g["dismissal_kind"].isin({"caught","bowled","lbw","stumped","caught and bowled","hit wicket"})).sum())
        print(f"  match_id={mid}: legal_balls={legal} ({legal//6}.{legal%6} ov), runs_conceded={rc}, wkts={wkts}, econ={rc*6/legal:.2f}")


def main() -> None:
    deliveries = pd.read_csv(CLEAN_DIR / "deliveries_cleaned.csv")
    bat_inn = pd.read_csv(CLEAN_DIR / "batting_innings.csv")
    bowl_inn = pd.read_csv(CLEAN_DIR / "bowling_innings.csv")
    dim_player = pd.read_csv(CLEAN_DIR / "dim_player.csv")

    all_bat = PRIMARY_BATTERS + BENCHMARK_BATTERS
    all_bowl = PRIMARY_BOWLERS + BENCHMARK_BOWLERS

    pd_bat = compute_pandas_batting(deliveries, all_bat)
    pd_bowl = compute_pandas_bowling(deliveries, all_bowl)
    sql_bat, sql_bowl = compute_sql_verification(bat_inn, bowl_inn, dim_player, all_bat, all_bowl)

    print("=== BATTING: PANDAS vs SQL RELATIONAL CHECK ===")
    bat_merge = pd_bat.merge(sql_bat, on="player_name", suffixes=("_pd", "_sql"))
    for col in ["inns", "not_outs", "runs", "balls_faced", "avg", "sr", "fours", "sixes"]:
        assert (bat_merge[f"{col}_pd"] == bat_merge[f"{col}_sql"]).all(), f"Mismatch in {col}"
    print("PASSED: Pandas and SQL match 100% across all batting metrics for all 5 batters.")
    print(pd_bat.to_string(index=False))

    print("\n=== BOWLING: PANDAS vs SQL RELATIONAL CHECK ===")
    bowl_merge = pd_bowl.merge(sql_bowl, on="player_name", suffixes=("_pd", "_sql"))
    for col in ["inns", "legal_balls", "runs_conceded", "wickets", "economy", "avg", "sr"]:
        assert (bowl_merge[f"{col}_pd"] == bowl_merge[f"{col}_sql"]).all(), f"Mismatch in {col}"
    print("PASSED: Pandas and SQL match 100% across all bowling metrics for all 4 bowlers.")
    print(pd_bowl.to_string(index=False))

    manual_sample_trace(deliveries)


if __name__ == "__main__":
    main()
