"""
Load Cleaned IPL CSVs into Oracle Database (via python-oracledb thin mode)
=========================================================================
Credentials are read from environment variables (never hardcoded):
    export ORACLE_USER="system"
    export ORACLE_PASSWORD="YourOraclePassword"
    export ORACLE_DSN="localhost:1521/XEPDB1"

Usage:
    python python/load_to_oracle.py
    python python/load_to_oracle.py --batch-size 5000
    python python/load_to_oracle.py --run-ddl

Author: Kamlesh Kumar (Roll No: 2500320100602)
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import numpy as np
import oracledb
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = PROJECT_ROOT / "data" / "cleaned"
SQL_DIR = PROJECT_ROOT / "sql"


def to_oracle_rows(df: pd.DataFrame, columns: list[str], int_cols: set[str] | None = None) -> list[tuple]:
    """Convert a DataFrame slice into Python tuples with None for NaN/NaT."""
    int_cols = int_cols or set()
    sub = df[columns].copy()
    records = []
    for row in sub.itertuples(index=False, name=None):
        cleaned_row = []
        for col_name, val in zip(columns, row):
            if pd.isna(val):
                cleaned_row.append(None)
            elif col_name in int_cols:
                cleaned_row.append(int(val))
            elif isinstance(val, (np.integer,)):
                cleaned_row.append(int(val))
            elif isinstance(val, (np.floating,)):
                cleaned_row.append(float(val))
            else:
                cleaned_row.append(val)
        records.append(tuple(cleaned_row))
    return records


def execute_ddl_file(cursor: oracledb.Cursor, ddl_path: Path) -> None:
    """Execute SQL statements separated by '/' (PL/SQL blocks) or ';'."""
    text = ddl_path.read_text(encoding="utf-8")
    # Split on standalone '/' lines first for PL/SQL anonymous blocks
    blocks = [b.strip() for b in text.split("\n/\n") if b.strip()]
    for block in blocks:
        if block.upper().startswith("BEGIN"):
            cursor.execute(block)
        else:
            for stmt in block.split(";"):
                stmt_clean = "\n".join(
                    line for line in stmt.splitlines() if not line.strip().startswith("--")
                ).strip()
                if stmt_clean:
                    cursor.execute(stmt_clean)


def batch_insert(
    cursor: oracledb.Cursor,
    sql: str,
    rows: list[tuple],
    table_name: str,
    batch_size: int,
) -> None:
    """Insert rows in batches using oracledb executemany()."""
    total = len(rows)
    for start in range(0, total, batch_size):
        chunk = rows[start : start + batch_size]
        cursor.executemany(sql, chunk)
    print(f"Loaded {total:,} rows into {table_name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Load cleaned IPL data into Oracle DB")
    parser.add_argument("--batch-size", type=int, default=5000, help="Batch size for executemany")
    parser.add_argument("--run-ddl", action="store_true", help="Run sql/01_ddl.sql before loading")
    args = parser.parse_args()

    user = os.getenv("ORACLE_USER")
    password = os.getenv("ORACLE_PASSWORD")
    dsn = os.getenv("ORACLE_DSN", "localhost:1521/XEPDB1")

    if not user or not password:
        raise SystemExit(
            "Missing ORACLE_USER or ORACLE_PASSWORD environment variables.\n"
            "Example:\n"
            '  export ORACLE_USER="system"\n'
            '  export ORACLE_PASSWORD="<your_password>"\n'
            '  export ORACLE_DSN="localhost:1521/XEPDB1"'
        )

    conn = oracledb.connect(user=user, password=password, dsn=dsn)
    cursor = conn.cursor()

    if args.run_ddl:
        print("Running DDL from sql/01_ddl.sql...")
        execute_ddl_file(cursor, SQL_DIR / "01_ddl.sql")
        conn.commit()

    # 1. DIM_SEASON
    dim_season = pd.read_csv(CLEAN_DIR / "dim_season.csv")
    dim_season["season_start_date"] = pd.to_datetime(dim_season["season_start_date"]).dt.date
    dim_season["season_end_date"] = pd.to_datetime(dim_season["season_end_date"]).dt.date
    cols_season = [
        "season", "total_matches", "completed_matches", "matches_with_ball_data",
        "matches_missing_ball_data", "has_full_ball_data", "season_start_date", "season_end_date",
    ]
    batch_insert(
        cursor,
        "INSERT INTO DIM_SEASON VALUES (:1, :2, :3, :4, :5, :6, :7, :8)",
        to_oracle_rows(dim_season, cols_season),
        "DIM_SEASON",
        args.batch_size,
    )

    # 2. DIM_TEAM
    dim_team = pd.read_csv(CLEAN_DIR / "dim_team.csv")
    batch_insert(
        cursor,
        "INSERT INTO DIM_TEAM VALUES (:1, :2, :3)",
        to_oracle_rows(dim_team, ["team_id", "team_name", "raw_aliases"]),
        "DIM_TEAM",
        args.batch_size,
    )

    # 3. DIM_VENUE
    dim_venue = pd.read_csv(CLEAN_DIR / "dim_venue.csv")
    batch_insert(
        cursor,
        "INSERT INTO DIM_VENUE VALUES (:1, :2, :3, :4)",
        to_oracle_rows(dim_venue, ["venue_id", "venue_name", "city", "matches_hosted"]),
        "DIM_VENUE",
        args.batch_size,
    )

    # 4. DIM_PLAYER
    dim_player = pd.read_csv(CLEAN_DIR / "dim_player.csv")
    cols_player = [
        "player_id", "player_name", "is_batsman", "is_bowler", "is_fielder", "only_in_2018_2019_pom"
    ]
    batch_insert(
        cursor,
        "INSERT INTO DIM_PLAYER VALUES (:1, :2, :3, :4, :5, :6)",
        to_oracle_rows(dim_player, cols_player),
        "DIM_PLAYER",
        args.batch_size,
    )

    # 5. DIM_MATCH
    matches = pd.read_csv(CLEAN_DIR / "matches_cleaned.csv")
    matches["match_date"] = pd.to_datetime(matches["match_date_str"]).dt.date
    cols_match = [
        "match_id", "season", "match_date", "venue_id", "team1_id", "team2_id",
        "toss_winner_id", "toss_decision", "result", "dl_applied", "winner_id",
        "win_by_runs", "win_by_wickets", "player_of_match", "umpire1", "umpire2",
        "umpire3", "has_ball_data", "is_completed_match",
    ]
    batch_insert(
        cursor,
        "INSERT INTO DIM_MATCH VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10, :11, :12, :13, :14, :15, :16, :17, :18, :19)",
        to_oracle_rows(matches, cols_match, int_cols={"winner_id"}),
        "DIM_MATCH",
        args.batch_size,
    )

    # 6. FACT_DELIVERIES
    deliv = pd.read_csv(CLEAN_DIR / "deliveries_cleaned.csv")
    cols_deliv = [
        "delivery_id", "match_id", "season", "inning", "batting_team_id", "bowling_team_id",
        "over", "raw_ball", "ball_in_over", "batsman_id", "non_striker_id", "bowler_id",
        "is_super_over", "wide_runs", "bye_runs", "legbye_runs", "noball_runs", "penalty_runs",
        "batsman_runs", "extra_runs", "total_runs", "player_dismissed_id", "dismissal_kind",
        "fielder_id", "is_substitute_fielder", "is_legal_ball", "is_ball_faced",
        "bowler_runs_conceded", "is_bowler_wicket", "match_phase",
    ]
    placeholders = ", ".join(f":{i}" for i in range(1, len(cols_deliv) + 1))
    batch_insert(
        cursor,
        f"INSERT INTO FACT_DELIVERIES VALUES ({placeholders})",
        to_oracle_rows(deliv, cols_deliv, int_cols={"player_dismissed_id", "fielder_id"}),
        "FACT_DELIVERIES",
        args.batch_size,
    )

    # 7. FACT_BATTING_INNINGS
    bat_inn = pd.read_csv(CLEAN_DIR / "batting_innings.csv")
    cols_bat = [
        "match_id", "season", "inning", "player_id", "batting_team", "bowling_team",
        "runs", "balls_faced", "fours", "sixes", "dot_balls", "is_dismissed",
        "dismissal_kind", "is_not_out", "strike_rate",
    ]
    placeholders_bat = ", ".join(f":{i}" for i in range(1, len(cols_bat) + 1))
    batch_insert(
        cursor,
        f"INSERT INTO FACT_BATTING_INNINGS VALUES ({placeholders_bat})",
        to_oracle_rows(bat_inn, cols_bat),
        "FACT_BATTING_INNINGS",
        args.batch_size,
    )

    # 8. FACT_BOWLING_INNINGS
    bowl_inn = pd.read_csv(CLEAN_DIR / "bowling_innings.csv")
    cols_bowl = [
        "match_id", "season", "inning", "player_id", "bowling_team", "batting_team",
        "total_balls_bowled", "legal_balls", "overs_decimal", "overs_display", "maidens",
        "runs_conceded", "wickets", "wides", "noballs", "dot_balls", "fours_conceded",
        "sixes_conceded", "economy", "bowling_avg", "bowling_sr",
    ]
    placeholders_bowl = ", ".join(f":{i}" for i in range(1, len(cols_bowl) + 1))
    batch_insert(
        cursor,
        f"INSERT INTO FACT_BOWLING_INNINGS VALUES ({placeholders_bowl})",
        to_oracle_rows(bowl_inn, cols_bowl),
        "FACT_BOWLING_INNINGS",
        args.batch_size,
    )

    conn.commit()
    cursor.close()
    conn.close()
    print("All tables committed to Oracle successfully.")


if __name__ == "__main__":
    main()
