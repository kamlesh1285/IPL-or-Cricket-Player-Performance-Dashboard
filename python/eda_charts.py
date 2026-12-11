"""
Generate EDA visualisations saved in reports/charts/.
Reads cleaned CSVs produced by python/clean_data.py.

Author: Kamlesh Kumar (Roll No: 2500320100602)
"""

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
CLEAN_DIR = PROJECT_ROOT / "data" / "cleaned"
CHART_DIR = PROJECT_ROOT / "reports" / "charts"

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["figure.dpi"] = 140


def chart_coverage_by_season(dim_season: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    seasons = dim_season["season"].astype(str)
    with_ball = dim_season["matches_with_ball_data"]
    missing_ball = dim_season["matches_missing_ball_data"]

    ax.bar(seasons, with_ball, label="Has Ball-by-Ball Data (2008-2017)", color="#1f77b4")
    ax.bar(
        seasons,
        missing_ball,
        bottom=with_ball,
        label="Missing Ball-by-Ball Data (2018-2019)",
        color="#d62728",
        alpha=0.85,
    )
    for i, (w, m) in enumerate(zip(with_ball, missing_ball)):
        total = w + m
        ax.text(i, total + 1.2, str(total), ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax.set_title("IPL Match & Ball-by-Ball Coverage by Season (2008-2019)", fontsize=13, fontweight="bold")
    ax.set_xlabel("Season")
    ax.set_ylabel("Number of Matches")
    ax.set_ylim(0, 88)
    ax.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "01_ball_data_coverage_by_season.png")
    plt.close(fig)


def chart_top10_batters(bat_inn: pd.DataFrame) -> None:
    career = (
        bat_inn.groupby("player_name", as_index=False)
        .agg(
            runs=("runs", "sum"),
            balls_faced=("balls_faced", "sum"),
            dismissals=("is_dismissed", "sum"),
        )
        .assign(
            strike_rate=lambda d: (d["runs"] * 100.0 / d["balls_faced"]).round(2),
            batting_avg=lambda d: np.where(d["dismissals"] > 0, (d["runs"] / d["dismissals"]).round(2), np.nan),
        )
        .sort_values(["runs", "strike_rate"], ascending=[False, False])
        .head(10)
        .iloc[::-1]
    )

    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(career["player_name"], career["runs"], color="#2b5c8f")
    for bar, (_, row) in zip(bars, career.iterrows()):
        ax.text(
            bar.get_width() + 50,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['runs']):,} runs (SR {row['strike_rate']:.1f}, Avg {row['batting_avg']:.1f})",
            va="center",
            fontsize=8.5,
        )
    ax.set_title("Top 10 IPL Run-Scorers (Ball Data: 2008-2017, Excl. Super Overs)", fontsize=12.5, fontweight="bold")
    ax.set_xlabel("Total Runs")
    ax.set_xlim(0, career["runs"].max() * 1.38)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "02_top10_batters_runs_sr.png")
    plt.close(fig)


def chart_top10_bowlers(bowl_inn: pd.DataFrame) -> None:
    career = (
        bowl_inn.groupby("player_name", as_index=False)
        .agg(
            wickets=("wickets", "sum"),
            runs_conceded=("runs_conceded", "sum"),
            legal_balls=("legal_balls", "sum"),
        )
        .assign(
            economy=lambda d: (d["runs_conceded"] * 6.0 / d["legal_balls"]).round(2),
            bowling_avg=lambda d: np.where(d["wickets"] > 0, (d["runs_conceded"] / d["wickets"]).round(2), np.nan),
        )
        .sort_values(["wickets", "economy"], ascending=[False, True])
        .head(10)
        .iloc[::-1]
    )

    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(career["player_name"], career["wickets"], color="#1b7837")
    for bar, (_, row) in zip(bars, career.iterrows()):
        ax.text(
            bar.get_width() + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['wickets'])} wkts (Econ {row['economy']:.2f}, Avg {row['bowling_avg']:.1f})",
            va="center",
            fontsize=8.5,
        )
    ax.set_title("Top 10 IPL Wicket-Takers (Ball Data: 2008-2017, Excl. Super Overs)", fontsize=12.5, fontweight="bold")
    ax.set_xlabel("Total Wickets (Bowler-Credited)")
    ax.set_xlim(0, career["wickets"].max() * 1.38)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "03_top10_bowlers_wickets_econ.png")
    plt.close(fig)


def chart_match_phases(deliveries: pd.DataFrame) -> None:
    reg = deliveries[deliveries["is_super_over"] == 0]
    order = ["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"]
    phase = (
        reg.groupby("match_phase", as_index=False)
        .agg(
            total_runs=("total_runs", "sum"),
            legal_balls=("is_legal_ball", "sum"),
            wickets=("player_dismissed", lambda s: int(s.notna().sum())),
        )
        .assign(
            run_rate=lambda d: d["total_runs"] * 6.0 / d["legal_balls"],
            wickets_per_over=lambda d: d["wickets"] * 6.0 / d["legal_balls"],
        )
    )
    phase["match_phase"] = pd.Categorical(phase["match_phase"], categories=order, ordered=True)
    phase = phase.sort_values("match_phase")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(phase["match_phase"], phase["run_rate"], color=["#4c72b0", "#55a868", "#c44e52"])
    axes[0].set_title("Run Rate by Match Phase (2008-2017)", fontweight="bold")
    axes[0].set_ylabel("Runs per Over")
    for i, v in enumerate(phase["run_rate"]):
        axes[0].text(i, v + 0.15, f"{v:.2f}", ha="center", fontweight="bold")
    axes[0].set_ylim(0, phase["run_rate"].max() * 1.18)

    axes[1].bar(phase["match_phase"], phase["wickets_per_over"], color=["#4c72b0", "#55a868", "#c44e52"])
    axes[1].set_title("Wickets per Over by Match Phase (2008-2017)", fontweight="bold")
    axes[1].set_ylabel("Wickets per Over")
    for i, v in enumerate(phase["wickets_per_over"]):
        axes[1].text(i, v + 0.015, f"{v:.3f}", ha="center", fontweight="bold")
    axes[1].set_ylim(0, phase["wickets_per_over"].max() * 1.18)

    fig.suptitle("IPL Scoring & Dismissal Intensity Across Match Phases (2008-2017)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "04_phase_scoring_and_wickets.png")
    plt.close(fig)


def chart_not_out_effect(bat_inn: pd.DataFrame) -> None:
    top15 = (
        bat_inn.groupby("player_name", as_index=False)
        .agg(
            runs=("runs", "sum"),
            innings=("match_id", "count"),
            dismissals=("is_dismissed", "sum"),
            not_outs=("is_not_out", "sum"),
        )
        .sort_values("runs", ascending=False)
        .head(15)
    )
    top15["runs_per_inns"] = top15["runs"] / top15["innings"]
    top15["batting_avg"] = top15["runs"] / top15["dismissals"]
    top15["avg_boost"] = top15["batting_avg"] - top15["runs_per_inns"]
    top15 = top15.sort_values("avg_boost", ascending=True)

    y = np.arange(len(top15))
    fig, ax = plt.subplots(figsize=(10.5, 6))
    ax.barh(y - 0.18, top15["runs_per_inns"], height=0.36, label="Runs / Innings (Naive)", color="#8da0cb")
    ax.barh(y + 0.18, top15["batting_avg"], height=0.36, label="True Batting Avg (Runs / Dismissals)", color="#fc8d62")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r['player_name']} ({int(r['not_outs'])} NO)" for _, r in top15.iterrows()])
    ax.set_xlabel("Average Runs")
    ax.set_title("Impact of Not-Out Innings on Batting Average (Top 15 Scorers, 2008-2017)", fontweight="bold")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "05_not_out_effect_on_avg.png")
    plt.close(fig)


def chart_team_win_pct(matches: pd.DataFrame) -> None:
    completed = matches[matches["is_completed_match"] == 1]
    t1 = completed[["team1", "winner"]].rename(columns={"team1": "team"})
    t2 = completed[["team2", "winner"]].rename(columns={"team2": "team"})
    played = pd.concat([t1, t2], ignore_index=True)
    summary = (
        played.groupby("team", as_index=False)
        .agg(
            completed_matches=("winner", "count"),
            wins=("winner", lambda s: int((s == played.loc[s.index, "team"]).sum())),
        )
    )
    summary["win_pct"] = (summary["wins"] * 100.0 / summary["completed_matches"]).round(2)
    summary = summary.sort_values("win_pct", ascending=True)

    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(summary["team"], summary["win_pct"], color="#386cb0")
    for bar, (_, row) in zip(bars, summary.iterrows()):
        ax.text(
            bar.get_width() + 0.6,
            bar.get_y() + bar.get_height() / 2,
            f"{row['win_pct']:.1f}% ({int(row['wins'])}/{int(row['completed_matches'])})",
            va="center",
            fontsize=8.5,
        )
    ax.set_title("IPL Franchise Win % Across Completed Matches (2008-2019)", fontsize=12.5, fontweight="bold")
    ax.set_xlabel("Win Percentage (%)")
    ax.set_xlim(0, 75)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "06_team_win_percentage_2008_2019.png")
    plt.close(fig)


def chart_auction_vs_runs(bat_inn: pd.DataFrame, mapping: pd.DataFrame) -> None:
    auc = pd.read_excel(RAW_DIR / "Auction.xlsx")
    auc.columns = auc.columns.str.strip()
    auc["PLAYER_CLEAN"] = auc["PLAYER"].astype(str).str.strip()
    auc_2020 = auc[auc["YEAR"] == 2020].copy()
    auc_2020 = auc_2020.merge(
        mapping[["official_name_clean", "deliveries_player_name"]].drop_duplicates(),
        left_on="PLAYER_CLEAN",
        right_on="official_name_clean",
        how="left",
    )
    career_runs = bat_inn.groupby("player_name", as_index=False)["runs"].sum()
    merged = auc_2020.merge(
        career_runs, left_on="deliveries_player_name", right_on="player_name", how="inner"
    )
    if merged.empty:
        return

    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    sns.scatterplot(
        data=merged,
        x="runs",
        y="PRICE(In crore Indian Rupees)",
        hue="TYPE",
        s=95,
        ax=ax,
    )
    for _, r in merged.iterrows():
        ax.text(r["runs"] + 25, r["PRICE(In crore Indian Rupees)"] + 0.15, r["PLAYER"], fontsize=7.5)
    ax.set_title(
        f"2020 Auction Price vs 2008-2017 IPL Runs (Small Sample: n={len(merged)} matched players)",
        fontsize=11.5,
        fontweight="bold",
    )
    ax.set_xlabel("Historical IPL Runs (2008-2017 Ball Data)")
    ax.set_ylabel("Auction Price (INR Crore)")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "07_auction_price_vs_runs.png")
    plt.close(fig)


def main() -> None:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    matches = pd.read_csv(CLEAN_DIR / "matches_cleaned.csv")
    deliveries = pd.read_csv(CLEAN_DIR / "deliveries_cleaned.csv")
    dim_season = pd.read_csv(CLEAN_DIR / "dim_season.csv")
    bat_inn = pd.read_csv(CLEAN_DIR / "batting_innings.csv")
    bowl_inn = pd.read_csv(CLEAN_DIR / "bowling_innings.csv")
    mapping = pd.read_csv(CLEAN_DIR / "player_name_mapping.csv")

    chart_coverage_by_season(dim_season)
    chart_top10_batters(bat_inn)
    chart_top10_bowlers(bowl_inn)
    chart_match_phases(deliveries)
    chart_not_out_effect(bat_inn)
    chart_team_win_pct(matches)
    chart_auction_vs_runs(bat_inn, mapping)
    print("Generated 7 EDA charts in", CHART_DIR)


if __name__ == "__main__":
    main()
