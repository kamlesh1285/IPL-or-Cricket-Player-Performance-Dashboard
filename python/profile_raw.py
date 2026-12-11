"""Profile all raw IPL dataset files in data/raw/ and print a detailed summary."""

from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def profile_dataframe(name: str, df: pd.DataFrame) -> None:
    """Print shape, columns, dtypes, nulls, and sample values for a DataFrame."""
    print(f"\n{'=' * 70}")
    print(f"FILE: {name}")
    print(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} columns")
    print(f"Duplicate full rows: {df.duplicated().sum():,}")
    print("\nColumns, Dtypes, Nulls, Unique counts:")
    summary = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "nulls": df.isna().sum(),
        "null_pct": (df.isna().mean() * 100).round(2),
        "nunique": df.nunique(dropna=True),
        "sample": [df[col].dropna().iloc[0] if df[col].notna().any() else None for col in df.columns],
    })
    print(summary.to_string())


def main() -> None:
    matches = pd.read_csv(RAW_DIR / "matches.csv")
    deliveries = pd.read_csv(RAW_DIR / "deliveries.csv")
    batsman = pd.read_excel(RAW_DIR / "Top_100_batsman.xlsx")
    bowlers = pd.read_excel(RAW_DIR / "Top_100_bowlers.xlsx")
    auction = pd.read_excel(RAW_DIR / "Auction.xlsx")

    profile_dataframe("matches.csv", matches)
    profile_dataframe("deliveries.csv", deliveries)
    profile_dataframe("Top_100_batsman.xlsx", batsman)
    profile_dataframe("Top_100_bowlers.xlsx", bowlers)
    profile_dataframe("Auction.xlsx", auction)

    print("\n" + "=" * 70)
    print("KEY CHECKS ON MATCHES & DELIVERIES")
    match_ids_m = set(matches["id"].unique())
    match_ids_d = set(deliveries["match_id"].unique())
    print(f"Matches in matches.csv: {len(match_ids_m)}")
    print(f"Matches in deliveries.csv: {len(match_ids_d)}")
    print(f"Deliveries match_ids missing from matches.csv: {len(match_ids_d - match_ids_m)}")
    print(f"Matches missing from deliveries.csv: {len(match_ids_m - match_ids_d)}")

    matches["has_ball_data"] = matches["id"].isin(match_ids_d)
    cov = (
        matches.groupby("season")
        .agg(total_matches=("id", "count"), with_ball_data=("has_ball_data", "sum"))
        .assign(missing_ball_data=lambda x: x["total_matches"] - x["with_ball_data"])
    )
    print("\nSeason coverage:")
    print(cov.to_string())

    print("\nResult value counts in matches.csv:")
    print(matches["result"].value_counts(dropna=False).to_string())

    print("\nUnique teams in matches.csv (team1):")
    print(sorted(matches["team1"].dropna().unique()))
    print("\nUnique teams in deliveries.csv (batting_team):")
    print(sorted(deliveries["batting_team"].dropna().unique()))

    print("\nUnique cities in matches.csv:")
    print(sorted(matches["city"].dropna().unique()))
    print("\nUnique venues in matches.csv:")
    for v in sorted(matches["venue"].dropna().unique()):
        c = matches.loc[matches["venue"] == v, "city"].dropna().unique().tolist()
        print(f"  {v!r} -> cities: {c}")

    print("\nSuper over balls:", int((deliveries["is_super_over"] == 1).sum()))
    dup_keys = deliveries.duplicated(subset=["match_id", "inning", "over", "ball"], keep=False)
    print(f"Rows sharing (match_id, inning, over, ball): {dup_keys.sum()}")
    if dup_keys.any():
        print(
            deliveries.loc[
                dup_keys,
                ["match_id", "inning", "over", "ball", "wide_runs", "noball_runs", "batsman", "bowler", "total_runs"],
            ]
            .head(25)
            .to_string()
        )

    print("\nDismissal kinds:")
    print(deliveries["dismissal_kind"].value_counts(dropna=False).to_string())

    print("\nDate formats sample (first 10 and last 10 unique):")
    print(matches["date"].head(10).tolist())
    print(matches["date"].tail(10).tolist())


if __name__ == "__main__":
    main()
