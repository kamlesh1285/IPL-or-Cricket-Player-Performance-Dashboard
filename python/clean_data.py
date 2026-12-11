"""
IPL Player Performance Data Cleaning & Aggregation Pipeline
===========================================================
Cleans raw Kaggle IPL datasets (`matches.csv`, `deliveries.csv`) and builds
star-schema dimensions, innings-level summaries, season leaderboards, and a
reviewed player name mapping against official Top-100 IPL spreadsheets.

Author: Kamlesh Kumar (Roll No: 2500320100602)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Project paths (generic, works from any working directory)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "cleaned"

# ---------------------------------------------------------------------------
# Standardisation mappings
# ---------------------------------------------------------------------------
TEAM_NAME_MAP: dict[str, str] = {
    "Rising Pune Supergiants": "Rising Pune Supergiant",
    "Delhi Daredevils": "Delhi Capitals",
    # Deccan Chargers (2008-2012) and Sunrisers Hyderabad (2013-2019) are kept
    # separate because they were legally distinct IPL franchises.
}

CITY_NAME_MAP: dict[str, str] = {
    "Bangalore": "Bengaluru",
}

VENUE_NAME_MAP: dict[str, str] = {
    "Feroz Shah Kotla Ground": "Feroz Shah Kotla",
    "M Chinnaswamy Stadium": "M. Chinnaswamy Stadium",
    "M. A. Chidambaram Stadium": "MA Chidambaram Stadium, Chepauk",
    "Punjab Cricket Association Stadium, Mohali": "Punjab Cricket Association IS Bindra Stadium, Mohali",
    "IS Bindra Stadium": "Punjab Cricket Association IS Bindra Stadium, Mohali",
    "Rajiv Gandhi Intl. Cricket Stadium": "Rajiv Gandhi International Stadium, Uppal",
    "ACA-VDCA Stadium": "Dr. Y.S. Rajasekhara Reddy ACA-VDCA Cricket Stadium",
    "Subrata Roy Sahara Stadium": "Maharashtra Cricket Association Stadium",
}

VENUE_CITY_OVERRIDE: dict[str, str] = {
    "Dubai International Cricket Stadium": "Dubai",
    "Punjab Cricket Association IS Bindra Stadium, Mohali": "Mohali",
    "M. Chinnaswamy Stadium": "Bengaluru",
}

BOWLER_DISMISSAL_KINDS: set[str] = {
    "caught",
    "bowled",
    "lbw",
    "stumped",
    "caught and bowled",
    "hit wicket",
}

# Explicit overrides where initials/surnames match multiple players in deliveries.csv
MANUAL_PLAYER_MAP: dict[str, str] = {
    "Virat Kohli": "V Kohli",
    "Suresh Raina": "SK Raina",
    "Rohit Sharma": "RG Sharma",
    "MS Dhoni": "MS Dhoni",
    "Dinesh Karthik": "KD Karthik",
    "Yuvraj Singh": "Yuvraj Singh",
    "Dwayne Bravo": "DJ Bravo",
    "Ross Taylor": "LRPL Taylor",
    "Venugopal Rao": "Y Venugopal Rao",
    "Albie Morkel": "JA Morkel",
    "Harbhajan Singh": "Harbhajan Singh",
    "Lasith Malinga": "SL Malinga",
    "Vinay Kumar": "R Vinay Kumar",
    "Sandeep Sharma": "Sandeep Sharma",
    "Praveen Kumar": "P Kumar",
    "Rahul Sharma": "R Sharma",
    "Thisara Perera": "NLTC Perera",
    "Amit Singh": "A Singh",
    "Harmeet Singh Bansal": "Harmeet Singh",
    "Brendon McCullum": "BB McCullum",
    "Ryan McLaren": "R McLaren",
    "Mitchell McClenaghan": "MJ McClenaghan",
    "Shaun Marsh": "SE Marsh",
    "Mitchell Marsh": "MR Marsh",
    "Christopher Morris": "CH Morris",
    "Patrick Cummins": "PJ Cummins",
    "Pat Cummins": "PJ Cummins",
    "Axar Rajesh Patel": "AR Patel",
    "Rashid Khan Arman": "Rashid Khan",
    "Benjamin Stokes": "BA Stokes",
    "KL Rahul": "KL Rahul",
    "M. Ashwin": "M Ashwin",
    "Mahela Jayawardene": "DPMD Jayawardene",
}


def parse_match_date(row: pd.Series) -> pd.Timestamp:
    """Parse mixed match date formats accurately using season context.

    Seasons 2008-2017 use US M/D/YYYY format; seasons 2018+ use D/M/YYYY
    or DD/MM/YY format. Parsing without this check swaps month and day.
    """
    raw = str(row["date"]).strip()
    if int(row["season"]) <= 2017:
        for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d-%m-%Y"):
            try:
                return pd.to_datetime(raw, format=fmt)
            except ValueError:
                continue
    else:
        for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"):
            try:
                return pd.to_datetime(raw, format=fmt)
            except ValueError:
                continue
    return pd.to_datetime(raw, dayfirst=True)


def clean_official_name(raw_name: str) -> str:
    """Normalise non-breaking spaces and missing word breaks in Excel names."""
    name = str(raw_name).replace("\xa0", " ").strip()
    # Fix known missing-space names like ViratKohli / LasithMalinga without
    # breaking McCullum / McClenaghan / de Villiers.
    name = re.sub(r"(?<!Mc)(?<=[a-z])([A-Z])", r" \1", name)
    name = re.sub(r"\s+", " ", name)
    return name


def format_cricket_overs(legal_balls: int) -> str:
    """Convert legal balls to cricket overs notation (e.g., 23 balls -> '3.5')."""
    overs = int(legal_balls) // 6
    balls = int(legal_balls) % 6
    return f"{overs}.{balls}"


def clean_matches(matches_raw: pd.DataFrame, deliveries_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean matches.csv and attach has_ball_data flag."""
    df = matches_raw.copy()
    stats: dict = {"matches_raw_rows": int(len(df))}

    # Standardise teams
    for col in ["team1", "team2", "toss_winner", "winner"]:
        df[f"{col}_raw"] = df[col]
        df[col] = df[col].replace(TEAM_NAME_MAP)

    # Standardise venue and city
    df["venue_raw"] = df["venue"]
    df["venue"] = df["venue"].replace(VENUE_NAME_MAP)
    df["city_raw"] = df["city"]
    df["city"] = df["city"].replace(CITY_NAME_MAP)

    null_city_before = int(df["city"].isna().sum())
    # Fill city from canonical venue mapping only where unambiguous
    for venue_name, city_name in VENUE_CITY_OVERRIDE.items():
        mask = df["venue"] == venue_name
        df.loc[mask, "city"] = city_name
    stats["null_cities_before"] = null_city_before
    stats["null_cities_after"] = int(df["city"].isna().sum())
    stats["cities_filled_from_venue"] = null_city_before - stats["null_cities_after"]

    # Parse date cleanly
    df["match_date"] = df.apply(parse_match_date, axis=1)
    df["match_date_str"] = df["match_date"].dt.strftime("%Y-%m-%d")

    # Cross-check missing winner & player_of_match against no-result matches
    stats["null_winner_total"] = int(df["winner"].isna().sum())
    stats["null_winner_no_result"] = int(
        df.loc[df["winner"].isna(), "result"].eq("no result").sum()
    )
    stats["null_pom_no_result"] = int(
        df.loc[df["player_of_match"].isna(), "result"].eq("no result").sum()
    )

    # Flag whether ball-by-ball data exists for this match
    match_ids_with_balls = set(deliveries_raw["match_id"].unique())
    df["has_ball_data"] = df["id"].isin(match_ids_with_balls).astype(int)
    df["is_completed_match"] = (df["result"] != "no result").astype(int)

    df = df.rename(columns={"id": "match_id"})
    stats["matches_cleaned_rows"] = int(len(df))
    stats["matches_with_ball_data"] = int(df["has_ball_data"].sum())
    stats["matches_without_ball_data"] = int((df["has_ball_data"] == 0).sum())
    return df, stats


def clean_deliveries(deliveries_raw: pd.DataFrame, matches_clean: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean deliveries.csv, fix 10-ball over key wrapping, and preserve flags."""
    df = deliveries_raw.copy()
    stats: dict = {"deliveries_raw_rows": int(len(df))}

    # Check orphan match IDs against matches_cleaned
    valid_match_ids = set(matches_clean["match_id"].unique())
    orphan_ids = set(df["match_id"].unique()) - valid_match_ids
    stats["orphan_match_ids"] = len(orphan_ids)

    # Investigate duplicate full rows & duplicate (match_id, inning, over, ball) keys
    stats["raw_exact_duplicate_rows"] = int(df.duplicated().sum())
    dup_key_mask = df.duplicated(subset=["match_id", "inning", "over", "ball"], keep=False)
    stats["raw_dup_key_rows"] = int(dup_key_mask.sum())

    # Assign true 1..N delivery sequence within each (match_id, inning, over).
    # In 9 ten-ball overs, raw `ball` wrapped from 9 back to 1 on the 10th ball;
    # preserving all rows and fixing ball_in_over prevents losing legitimate balls.
    df = df.reset_index(drop=True)
    df["delivery_id"] = df.index + 1
    df["raw_ball"] = df["ball"]
    df["ball_in_over"] = df.groupby(["match_id", "inning", "over"]).cumcount() + 1

    # Standardise team names
    df["batting_team"] = df["batting_team"].replace(TEAM_NAME_MAP)
    df["bowling_team"] = df["bowling_team"].replace(TEAM_NAME_MAP)

    # Handle '(sub)' suffix on substitute fielders without losing the flag
    df["fielder_raw"] = df["fielder"]
    df["is_substitute_fielder"] = (
        df["fielder"].fillna("").str.contains(r"\(sub\)$", regex=True).astype(int)
    )
    df["fielder"] = df["fielder"].str.replace(r"\s*\(sub\)$", "", regex=True)

    # Join season from matches
    season_map = matches_clean.set_index("match_id")["season"].to_dict()
    df["season"] = df["match_id"].map(season_map)

    # Delivery-level analytical flags (for uniform SQL / Power BI calculations)
    df["is_legal_ball"] = ((df["wide_runs"] == 0) & (df["noball_runs"] == 0)).astype(int)
    df["is_ball_faced"] = (df["wide_runs"] == 0).astype(int)
    df["bowler_runs_conceded"] = (
        df["total_runs"] - df["bye_runs"] - df["legbye_runs"] - df["penalty_runs"]
    )
    df["is_bowler_wicket"] = (
        df["player_dismissed"].notna() & df["dismissal_kind"].isin(BOWLER_DISMISSAL_KINDS)
    ).astype(int)
    df["match_phase"] = np.select(
        [df["over"] <= 6, df["over"] <= 15, df["over"] >= 16],
        ["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"],
        default="Other",
    )

    stats["super_over_balls"] = int((df["is_super_over"] == 1).sum())
    stats["super_over_matches"] = int(df.loc[df["is_super_over"] == 1, "match_id"].nunique())
    stats["deliveries_cleaned_rows"] = int(len(df))
    stats["post_fix_dup_keys"] = int(
        df.duplicated(subset=["match_id", "inning", "over", "ball_in_over"]).sum()
    )
    return df, stats


def build_dimensions(matches_clean: pd.DataFrame, deliveries_clean: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Construct star-schema dimension tables."""
    # DIM_SEASON
    cov = (
        matches_clean.groupby("season")
        .agg(
            total_matches=("match_id", "count"),
            completed_matches=("is_completed_match", "sum"),
            matches_with_ball_data=("has_ball_data", "sum"),
            season_start_date=("match_date_str", "min"),
            season_end_date=("match_date_str", "max"),
        )
        .reset_index()
    )
    cov["matches_missing_ball_data"] = cov["total_matches"] - cov["matches_with_ball_data"]
    cov["has_full_ball_data"] = (cov["matches_missing_ball_data"] == 0).astype(int)
    dim_season = cov

    # DIM_TEAM
    all_teams = sorted(
        set(matches_clean["team1"]).union(set(matches_clean["team2"]))
    )
    raw_variants: dict[str, list[str]] = {}
    for t in all_teams:
        raws = sorted(
            set(matches_clean.loc[matches_clean["team1"] == t, "team1_raw"]).union(
                set(matches_clean.loc[matches_clean["team2"] == t, "team2_raw"])
            ).union(
                set(deliveries_clean.loc[deliveries_clean["batting_team"] == t, "batting_team"])
            )
        )
        # Ensure known raw name from deliveries if mapped
        for k, v in TEAM_NAME_MAP.items():
            if v == t and k not in raws:
                raws.append(k)
        raw_variants[t] = sorted(set(raws))

    dim_team = pd.DataFrame(
        {
            "team_id": range(1, len(all_teams) + 1),
            "team_name": all_teams,
            "raw_aliases": [", ".join(raw_variants[t]) for t in all_teams],
        }
    )

    # DIM_VENUE
    venues_df = (
        matches_clean.groupby(["venue", "city"], as_index=False)
        .agg(matches_hosted=("match_id", "count"))
        .sort_values(["venue", "city"])
        .reset_index(drop=True)
    )
    venues_df.insert(0, "venue_id", range(1, len(venues_df) + 1))
    venues_df = venues_df.rename(columns={"venue": "venue_name"})
    dim_venue = venues_df

    # DIM_PLAYER (union of batsman, non_striker, bowler, player_dismissed, fielder)
    batters = set(deliveries_clean["batsman"].dropna().unique())
    non_strikers = set(deliveries_clean["non_striker"].dropna().unique())
    bowlers = set(deliveries_clean["bowler"].dropna().unique())
    dismissed = set(deliveries_clean["player_dismissed"].dropna().unique())
    fielders = set(deliveries_clean["fielder"].dropna().unique())
    pom_players = set(matches_clean["player_of_match"].dropna().unique())

    all_players = sorted(batters | non_strikers | bowlers | dismissed | fielders | pom_players)
    dim_player = pd.DataFrame(
        {
            "player_id": range(1, len(all_players) + 1),
            "player_name": all_players,
            "is_batsman": [int(p in (batters | non_strikers | dismissed)) for p in all_players],
            "is_bowler": [int(p in bowlers) for p in all_players],
            "is_fielder": [int(p in fielders) for p in all_players],
            "only_in_2018_2019_pom": [
                int(p not in (batters | non_strikers | bowlers | dismissed | fielders))
                for p in all_players
            ],
        }
    )

    return {
        "dim_season": dim_season,
        "dim_team": dim_team,
        "dim_venue": dim_venue,
        "dim_player": dim_player,
    }


def build_innings_tables(
    deliveries_clean: pd.DataFrame, dim_player: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build innings-level batting and bowling fact tables (regular innings only)."""
    reg = deliveries_clean[deliveries_clean["is_super_over"] == 0].copy()
    player_id_map = dim_player.set_index("player_name")["player_id"].to_dict()

    # --- Batting Innings ---
    # Include both strikers and anyone dismissed (e.g. non-striker run out without facing a ball)
    strikers = (
        reg.groupby(["match_id", "season", "inning", "batting_team", "bowling_team", "batsman"], as_index=False)
        .agg(
            runs=("batsman_runs", "sum"),
            balls_faced=("is_ball_faced", "sum"),
            fours=("batsman_runs", lambda s: int((s == 4).sum())),
            sixes=("batsman_runs", lambda s: int((s == 6).sum())),
            dot_balls=("batsman_runs", lambda s: int((s == 0).sum())),
            first_ball_id=("delivery_id", "min"),
        )
        .rename(columns={"batsman": "player_name"})
    )

    # All dismissals excluding retired hurt
    dismissal_rows = reg[reg["player_dismissed"].notna()][
        ["match_id", "season", "inning", "batting_team", "bowling_team", "player_dismissed", "dismissal_kind", "delivery_id"]
    ].copy()
    dismissal_rows = dismissal_rows.rename(columns={"player_dismissed": "player_name"})

    # Keep first dismissal record per (match_id, inning, player_name)
    dismissal_agg = (
        dismissal_rows.sort_values("delivery_id")
        .groupby(["match_id", "inning", "player_name"], as_index=False)
        .first()
    )

    bat_inn = strikers.merge(
        dismissal_agg[["match_id", "inning", "player_name", "dismissal_kind"]],
        on=["match_id", "inning", "player_name"],
        how="outer",
    )

    # Fill metadata for any player dismissed without facing a ball
    inn_meta = (
        reg[["match_id", "season", "inning", "batting_team", "bowling_team"]]
        .drop_duplicates()
    )
    bat_inn = bat_inn.drop(columns=["season", "batting_team", "bowling_team"]).merge(
        inn_meta, on=["match_id", "inning"], how="left"
    )
    for col in ["runs", "balls_faced", "fours", "sixes", "dot_balls"]:
        bat_inn[col] = bat_inn[col].fillna(0).astype(int)

    bat_inn["is_dismissed"] = (
        bat_inn["dismissal_kind"].notna() & (bat_inn["dismissal_kind"] != "retired hurt")
    ).astype(int)
    bat_inn["is_not_out"] = (bat_inn["is_dismissed"] == 0).astype(int)
    bat_inn["strike_rate"] = np.where(
        bat_inn["balls_faced"] > 0,
        (bat_inn["runs"] * 100.0 / bat_inn["balls_faced"]).round(2),
        np.nan,
    )
    bat_inn["player_id"] = bat_inn["player_name"].map(player_id_map)
    bat_inn = bat_inn.sort_values(["match_id", "inning", "first_ball_id", "player_name"]).reset_index(drop=True)

    # --- Bowling Innings ---
    # Maiden overs: overs with >= 6 legal balls and 0 runs conceded by bowler
    over_summary = (
        reg.groupby(["match_id", "inning", "bowler", "over"], as_index=False)
        .agg(
            legal_balls=("is_legal_ball", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
        )
    )
    over_summary["is_maiden"] = (
        (over_summary["legal_balls"] >= 6) & (over_summary["runs_conceded"] == 0)
    ).astype(int)
    maidens_df = over_summary.groupby(["match_id", "inning", "bowler"], as_index=False)["is_maiden"].sum()
    maidens_df = maidens_df.rename(columns={"is_maiden": "maidens"})

    bowl_inn = (
        reg.groupby(["match_id", "season", "inning", "bowling_team", "batting_team", "bowler"], as_index=False)
        .agg(
            total_balls_bowled=("delivery_id", "count"),
            legal_balls=("is_legal_ball", "sum"),
            runs_conceded=("bowler_runs_conceded", "sum"),
            wickets=("is_bowler_wicket", "sum"),
            wides=("wide_runs", lambda s: int((s > 0).sum())),
            noballs=("noball_runs", lambda s: int((s > 0).sum())),
            dot_balls=("bowler_runs_conceded", lambda s: int((s == 0).sum())),
            fours_conceded=("batsman_runs", lambda s: int((s == 4).sum())),
            sixes_conceded=("batsman_runs", lambda s: int((s == 6).sum())),
        )
        .merge(maidens_df, on=["match_id", "inning", "bowler"], how="left")
    )
    bowl_inn = bowl_inn.rename(columns={"bowler": "player_name"})
    bowl_inn["maidens"] = bowl_inn["maidens"].fillna(0).astype(int)
    bowl_inn["overs_decimal"] = (bowl_inn["legal_balls"] / 6.0).round(4)
    bowl_inn["overs_display"] = bowl_inn["legal_balls"].apply(format_cricket_overs)
    bowl_inn["economy"] = np.where(
        bowl_inn["legal_balls"] > 0,
        (bowl_inn["runs_conceded"] * 6.0 / bowl_inn["legal_balls"]).round(2),
        np.nan,
    )
    bowl_inn["bowling_avg"] = np.where(
        bowl_inn["wickets"] > 0,
        (bowl_inn["runs_conceded"] / bowl_inn["wickets"]).round(2),
        np.nan,
    )
    bowl_inn["bowling_sr"] = np.where(
        bowl_inn["wickets"] > 0,
        (bowl_inn["legal_balls"] / bowl_inn["wickets"]).round(2),
        np.nan,
    )
    bowl_inn["player_id"] = bowl_inn["player_name"].map(player_id_map)
    bowl_inn = bowl_inn.sort_values(["match_id", "inning", "player_name"]).reset_index(drop=True)

    return bat_inn, bowl_inn


def build_season_summaries(
    bat_inn: pd.DataFrame, bowl_inn: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aggregate batting and bowling summaries per season with RANK and DENSE_RANK."""
    # --- Season Batting Summary ---
    # Determine highest score with not-out marker (prefer not-out if tie on max score)
    bat_sorted = bat_inn.sort_values(
        ["season", "player_name", "runs", "is_not_out"], ascending=[True, True, False, False]
    )
    hs_df = (
        bat_sorted.groupby(["season", "player_name"], as_index=False)
        .first()[["season", "player_name", "runs", "is_not_out"]]
        .rename(columns={"runs": "hs_runs", "is_not_out": "hs_not_out"})
    )
    hs_df["hs_display"] = hs_df.apply(
        lambda r: f"{int(r['hs_runs'])}*" if r["hs_not_out"] == 1 else f"{int(r['hs_runs'])}",
        axis=1,
    )

    s_bat = (
        bat_inn.groupby(["season", "player_id", "player_name"], as_index=False)
        .agg(
            teams=("batting_team", lambda s: ", ".join(sorted(set(s)))),
            matches_batted=("match_id", "nunique"),
            innings=("match_id", "count"),
            not_outs=("is_not_out", "sum"),
            dismissals=("is_dismissed", "sum"),
            runs=("runs", "sum"),
            balls_faced=("balls_faced", "sum"),
            hundreds=("runs", lambda s: int((s >= 100).sum())),
            fifties=("runs", lambda s: int(((s >= 50) & (s < 100)).sum())),
            fours=("fours", "sum"),
            sixes=("sixes", "sum"),
        )
        .merge(hs_df, on=["season", "player_name"], how="left")
    )
    s_bat["batting_avg"] = np.where(
        s_bat["dismissals"] > 0,
        (s_bat["runs"] / s_bat["dismissals"]).round(2),
        np.nan,
    )
    s_bat["strike_rate"] = np.where(
        s_bat["balls_faced"] > 0,
        (s_bat["runs"] * 100.0 / s_bat["balls_faced"]).round(2),
        np.nan,
    )
    s_bat["season_rank"] = (
        s_bat.groupby("season")["runs"].rank(method="min", ascending=False).astype(int)
    )
    s_bat["season_dense_rank"] = (
        s_bat.groupby("season")["runs"].rank(method="dense", ascending=False).astype(int)
    )
    s_bat = s_bat.sort_values(
        ["season", "runs", "strike_rate", "balls_faced", "player_name"],
        ascending=[True, False, False, True, True],
    ).reset_index(drop=True)
    s_bat["season_row_num"] = s_bat.groupby("season").cumcount() + 1

    # --- Season Bowling Summary ---
    s_bowl = (
        bowl_inn.groupby(["season", "player_id", "player_name"], as_index=False)
        .agg(
            teams=("bowling_team", lambda s: ", ".join(sorted(set(s)))),
            matches_bowled=("match_id", "nunique"),
            innings=("match_id", "count"),
            legal_balls=("legal_balls", "sum"),
            maidens=("maidens", "sum"),
            runs_conceded=("runs_conceded", "sum"),
            wickets=("wickets", "sum"),
            four_wickets=("wickets", lambda s: int((s == 4).sum())),
            five_wickets=("wickets", lambda s: int((s >= 5).sum())),
        )
    )
    s_bowl["overs_decimal"] = (s_bowl["legal_balls"] / 6.0).round(4)
    s_bowl["overs_display"] = s_bowl["legal_balls"].apply(format_cricket_overs)
    s_bowl["economy"] = np.where(
        s_bowl["legal_balls"] > 0,
        (s_bowl["runs_conceded"] * 6.0 / s_bowl["legal_balls"]).round(2),
        np.nan,
    )
    s_bowl["bowling_avg"] = np.where(
        s_bowl["wickets"] > 0,
        (s_bowl["runs_conceded"] / s_bowl["wickets"]).round(2),
        np.nan,
    )
    s_bowl["bowling_sr"] = np.where(
        s_bowl["wickets"] > 0,
        (s_bowl["legal_balls"] / s_bowl["wickets"]).round(2),
        np.nan,
    )
    s_bowl["season_rank"] = (
        s_bowl.groupby("season")["wickets"].rank(method="min", ascending=False).astype(int)
    )
    s_bowl["season_dense_rank"] = (
        s_bowl.groupby("season")["wickets"].rank(method="dense", ascending=False).astype(int)
    )
    s_bowl = s_bowl.sort_values(
        ["season", "wickets", "economy", "bowling_avg", "player_name"],
        ascending=[True, False, True, True, True],
    ).reset_index(drop=True)
    s_bowl["season_row_num"] = s_bowl.groupby("season").cumcount() + 1

    return s_bat, s_bowl


def build_player_name_mapping(dim_player: pd.DataFrame) -> pd.DataFrame:
    """Create a reviewed player name mapping between deliveries and official Excel sources."""
    batsman_xl = pd.read_excel(RAW_DIR / "Top_100_batsman.xlsx")
    bowlers_xl = pd.read_excel(RAW_DIR / "Top_100_bowlers.xlsx")
    auction_xl = pd.read_excel(RAW_DIR / "Auction.xlsx")

    d_players = sorted(dim_player["player_name"].tolist())
    player_id_map = dim_player.set_index("player_name")["player_id"].to_dict()

    records: dict[str, dict] = {}

    def register(raw_name: str, source: str) -> None:
        cleaned = clean_official_name(raw_name)
        if cleaned not in records:
            records[cleaned] = {
                "official_name_clean": cleaned,
                "official_name_raw": str(raw_name),
                "sources": set(),
            }
        records[cleaned]["sources"].add(source)

    for n in batsman_xl["PLAYER"]:
        register(n, "Top_100_batsman")
    for n in bowlers_xl["PLAYER"]:
        register(n, "Top_100_bowlers")
    for n in auction_xl["PLAYER"]:
        register(n, "Auction")

    rows = []
    for clean_name, info in sorted(records.items()):
        if clean_name in MANUAL_PLAYER_MAP:
            matched = MANUAL_PLAYER_MAP[clean_name]
            status = "Manual Reviewed"
        else:
            parts = clean_name.split()
            last = parts[-1].lower()
            first_init = parts[0][0].lower()
            cands = [
                p for p in d_players
                if p.lower().endswith(last) and p[0].lower() == first_init
            ]
            if len(cands) == 1:
                matched = cands[0]
                status = "Exact Initial+Surname"
            else:
                matched = None
                status = "Not in 2008-2017 deliveries"
        rows.append(
            {
                "official_name_clean": clean_name,
                "official_name_raw": info["official_name_raw"],
                "deliveries_player_name": matched,
                "player_id": player_id_map.get(matched) if matched else None,
                "sources": "; ".join(sorted(info["sources"])),
                "match_status": status,
            }
        )

    mapping_df = pd.DataFrame(rows)
    return mapping_df


def analyze_short_innings(deliveries_clean: pd.DataFrame, matches_clean: pd.DataFrame) -> dict:
    """Classify innings with < 20 overs so legitimate shortened innings are not mislabelled."""
    reg = deliveries_clean[deliveries_clean["is_super_over"] == 0]
    inn = (
        reg.groupby(["match_id", "inning"], as_index=False)
        .agg(
            legal_balls=("is_legal_ball", "sum"),
            wickets=("player_dismissed", lambda s: int(s.notna().sum())),
        )
        .merge(
            matches_clean[["match_id", "result", "dl_applied", "win_by_wickets"]],
            on="match_id",
            how="left",
        )
    )
    short = inn[inn["legal_balls"] < 120]
    chases = int(((short["inning"] == 2) & (short["win_by_wickets"] > 0)).sum())
    all_out = int((short["wickets"] == 10).sum())
    dl = int((short["dl_applied"] == 1).sum())
    no_res = int((short["result"] == "no result").sum())
    remaining = short[
        ~((short["inning"] == 2) & (short["win_by_wickets"] > 0))
        & (short["wickets"] < 10)
        & (short["dl_applied"] == 0)
        & (short["result"] != "no result")
    ]
    return {
        "total_regular_innings": int(len(inn)),
        "innings_under_20_overs": int(len(short)),
        "successful_chases": chases,
        "all_out_10_wickets": all_out,
        "dl_applied_shortened": dl,
        "no_result_shortened": no_res,
        "pre_reduced_or_9wkt_absent": int(len(remaining)),
    }


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    matches_raw = pd.read_csv(RAW_DIR / "matches.csv")
    deliveries_raw = pd.read_csv(RAW_DIR / "deliveries.csv")

    matches_clean, m_stats = clean_matches(matches_raw, deliveries_raw)
    deliveries_clean, d_stats = clean_deliveries(deliveries_raw, matches_clean)
    dims = build_dimensions(matches_clean, deliveries_clean)

    # Map foreign keys onto matches_cleaned and deliveries_cleaned
    team_id_map = dims["dim_team"].set_index("team_name")["team_id"].to_dict()
    venue_id_map = dims["dim_venue"].set_index(["venue_name", "city"])["venue_id"].to_dict()
    player_id_map = dims["dim_player"].set_index("player_name")["player_id"].to_dict()

    matches_clean["team1_id"] = matches_clean["team1"].map(team_id_map)
    matches_clean["team2_id"] = matches_clean["team2"].map(team_id_map)
    matches_clean["toss_winner_id"] = matches_clean["toss_winner"].map(team_id_map)
    matches_clean["winner_id"] = matches_clean["winner"].map(team_id_map)
    matches_clean["venue_id"] = [
        venue_id_map[(v, c)] for v, c in zip(matches_clean["venue"], matches_clean["city"])
    ]

    deliveries_clean["batting_team_id"] = deliveries_clean["batting_team"].map(team_id_map)
    deliveries_clean["bowling_team_id"] = deliveries_clean["bowling_team"].map(team_id_map)
    deliveries_clean["batsman_id"] = deliveries_clean["batsman"].map(player_id_map)
    deliveries_clean["non_striker_id"] = deliveries_clean["non_striker"].map(player_id_map)
    deliveries_clean["bowler_id"] = deliveries_clean["bowler"].map(player_id_map)
    deliveries_clean["player_dismissed_id"] = deliveries_clean["player_dismissed"].map(player_id_map)
    deliveries_clean["fielder_id"] = deliveries_clean["fielder"].map(player_id_map)

    bat_inn, bowl_inn = build_innings_tables(deliveries_clean, dims["dim_player"])
    s_bat, s_bowl = build_season_summaries(bat_inn, bowl_inn)
    mapping_df = build_player_name_mapping(dims["dim_player"])
    short_stats = analyze_short_innings(deliveries_clean, matches_clean)

    # Save all 11 required cleaned outputs
    matches_clean.to_csv(CLEAN_DIR / "matches_cleaned.csv", index=False)
    deliveries_clean.to_csv(CLEAN_DIR / "deliveries_cleaned.csv", index=False)
    dims["dim_player"].to_csv(CLEAN_DIR / "dim_player.csv", index=False)
    dims["dim_team"].to_csv(CLEAN_DIR / "dim_team.csv", index=False)
    dims["dim_venue"].to_csv(CLEAN_DIR / "dim_venue.csv", index=False)
    dims["dim_season"].to_csv(CLEAN_DIR / "dim_season.csv", index=False)
    bat_inn.to_csv(CLEAN_DIR / "batting_innings.csv", index=False)
    bowl_inn.to_csv(CLEAN_DIR / "bowling_innings.csv", index=False)
    s_bat.to_csv(CLEAN_DIR / "season_batting_summary.csv", index=False)
    s_bowl.to_csv(CLEAN_DIR / "season_bowling_summary.csv", index=False)
    mapping_df.to_csv(CLEAN_DIR / "player_name_mapping.csv", index=False)

    # Key test case summary counts
    zero_dismissal_batters = int(
        (bat_inn.groupby("player_name")["is_dismissed"].sum() == 0).sum()
    )
    bat_ties = s_bat[s_bat.duplicated(subset=["season", "runs"], keep=False) & (s_bat["season_rank"] <= 15)]
    bowl_ties = s_bowl[s_bowl.duplicated(subset=["season", "wickets"], keep=False) & (s_bowl["season_rank"] <= 15)]

    summary = {
        "matches": m_stats,
        "deliveries": d_stats,
        "short_innings": short_stats,
        "key_test_cases": {
            "not_out_innings_count": int(bat_inn["is_not_out"].sum()),
            "retired_hurt_excluded_from_dismissals": int(
                (deliveries_clean["dismissal_kind"] == "retired hurt").sum()
            ),
            "batters_with_zero_dismissals_null_avg": zero_dismissal_batters,
            "top15_season_batting_rank_tie_rows": int(len(bat_ties)),
            "top15_season_bowling_rank_tie_rows": int(len(bowl_ties)),
        },
        "row_counts": {
            "matches_cleaned": int(len(matches_clean)),
            "deliveries_cleaned": int(len(deliveries_clean)),
            "dim_player": int(len(dims["dim_player"])),
            "dim_team": int(len(dims["dim_team"])),
            "dim_venue": int(len(dims["dim_venue"])),
            "dim_season": int(len(dims["dim_season"])),
            "batting_innings": int(len(bat_inn)),
            "bowling_innings": int(len(bowl_inn)),
            "season_batting_summary": int(len(s_bat)),
            "season_bowling_summary": int(len(s_bowl)),
            "player_name_mapping": int(len(mapping_df)),
        },
    }

    with open(CLEAN_DIR / "cleaning_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("=== BEFORE / AFTER CLEANING SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
