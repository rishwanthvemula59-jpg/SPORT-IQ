"""Feature engineering for Player DNA, Clustering, and Recommendations."""
import numpy as np
import pandas as pd

from pipelines.calculate_stats import safe_div


def compute_player_features(pms_df: pd.DataFrame, deliveries_df: pd.DataFrame) -> pd.DataFrame:
    """Compute career-level player features from player_match_stats and deliveries."""
    pms_sorted = pms_df.sort_values(["player_id", "match_date"])

    # Recent form: average runs in last 5 batted innings
    batted = pms_sorted[pms_sorted["balls_faced"] > 0].copy()
    recent_form = (
        batted.groupby("player_id")
        .tail(5)
        .groupby("player_id")["runs_scored"]
        .mean()
        .round(2)
        .rename("recent_form")
    )
    score_std = (
        batted.groupby("player_id")["runs_scored"]
        .std(ddof=0)
        .fillna(0.0)
        .round(2)
        .rename("score_std")
    )

    # Dot ball percentage per batter
    main_deliv = deliveries_df[deliveries_df["innings_number"] <= 2]
    legal_bat = main_deliv[main_deliv["wides"] == 0]
    dot_balls = (
        legal_bat.assign(is_dot=(legal_bat["runs_batter"] == 0).astype(int))
        .groupby("batter_id")
        .agg(dots=("is_dot", "sum"), bf=("is_dot", "count"))
    )
    dot_balls["dot_ball_pct"] = (dot_balls["dots"] * 100.0 / dot_balls["bf"].replace(0, np.nan)).round(2)

    agg = pms_sorted.groupby("player_id", as_index=False).agg(
        matches=("match_id", "nunique"),
        runs=("runs_scored", "sum"),
        balls_faced=("balls_faced", "sum"),
        dismissals=("dismissed", "sum"),
        fours=("fours", "sum"),
        sixes=("sixes", "sum"),
        balls_bowled=("balls_bowled", "sum"),
        runs_conceded=("runs_conceded", "sum"),
        wickets=("wickets_taken", "sum"),
    )

    agg["batting_avg"] = agg.apply(lambda r: safe_div(r["runs"], r["dismissals"]), axis=1)
    agg["strike_rate"] = agg.apply(lambda r: safe_div(r["runs"], r["balls_faced"], 100.0), axis=1)
    agg["boundary_pct"] = agg.apply(
        lambda r: safe_div(r["fours"] * 4 + r["sixes"] * 6, r["runs"], 100.0), axis=1
    )
    agg["economy"] = agg.apply(lambda r: safe_div(r["runs_conceded"], r["balls_bowled"], 6.0), axis=1)
    agg["bowling_avg"] = agg.apply(lambda r: safe_div(r["runs_conceded"], r["wickets"]), axis=1)
    agg["bowling_sr"] = agg.apply(lambda r: safe_div(r["balls_bowled"], r["wickets"]), axis=1)

    agg = agg.merge(recent_form, on="player_id", how="left")
    agg = agg.merge(score_std, on="player_id", how="left")
    agg = agg.merge(dot_balls[["dot_ball_pct"]], left_on="player_id", right_index=True, how="left")

    cols = [
        "player_id",
        "matches",
        "runs",
        "batting_avg",
        "strike_rate",
        "boundary_pct",
        "dot_ball_pct",
        "score_std",
        "recent_form",
        "wickets",
        "economy",
        "bowling_avg",
        "bowling_sr",
    ]
    return agg[cols]
