"""Accurate cricket statistics calculation from ball-by-ball deliveries."""
from typing import Optional
import numpy as np
import pandas as pd

BOWLER_WICKET_KINDS = {
    "bowled",
    "caught",
    "caught and bowled",
    "lbw",
    "stumped",
    "hit wicket",
}


def format_overs(legal_balls: int) -> str:
    """Format legal balls into cricket overs notation (e.g., 119 -> '19.5')."""
    if legal_balls < 0:
        return "0.0"
    return f"{legal_balls // 6}.{legal_balls % 6}"


def safe_div(num: float, den: float, mult: float = 1.0) -> Optional[float]:
    """Return None instead of ZeroDivisionError or inf."""
    if den is None or den == 0 or pd.isna(den):
        return None
    return round(float(num) * mult / float(den), 2)


def compute_player_match_stats(deliveries_df: pd.DataFrame, matches_df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-player per-match batting and bowling statistics."""
    main_deliv = deliveries_df[deliveries_df["innings_number"] <= 2].copy()
    main_deliv["ball_faced"] = (main_deliv["wides"] == 0).astype(int)
    main_deliv["is_four"] = ((main_deliv["runs_batter"] == 4) & (main_deliv["wides"] == 0)).astype(int)
    main_deliv["is_six"] = ((main_deliv["runs_batter"] == 6) & (main_deliv["wides"] == 0)).astype(int)
    main_deliv["legal_ball"] = ((main_deliv["wides"] == 0) & (main_deliv["noballs"] == 0)).astype(int)
    main_deliv["bowler_runs"] = main_deliv["runs_total"] - main_deliv["byes"] - main_deliv["legbyes"]
    main_deliv["bowler_wicket"] = (
        (main_deliv["is_wicket"] == 1) & (main_deliv["wicket_kind"].isin(BOWLER_WICKET_KINDS))
    ).astype(int)

    bat_grp = (
        main_deliv.groupby(["match_id", "batter_id", "batting_team", "bowling_team"], as_index=False)
        .agg(
            runs_scored=("runs_batter", "sum"),
            balls_faced=("ball_faced", "sum"),
            fours=("is_four", "sum"),
            sixes=("is_six", "sum"),
        )
        .rename(columns={"batter_id": "player_id", "batting_team": "team_name", "bowling_team": "opponent"})
    )

    # Dismissals (including run-outs where player_out_id == batter)
    dismissals_df = main_deliv[main_deliv["is_wicket"] == 1][["match_id", "player_out_id"]].dropna()
    dismissals_df = dismissals_df.assign(dismissed=1).drop_duplicates(subset=["match_id", "player_out_id"])
    bat_grp = bat_grp.merge(
        dismissals_df.rename(columns={"player_out_id": "player_id"}),
        on=["match_id", "player_id"],
        how="left",
    )
    bat_grp["dismissed"] = bat_grp["dismissed"].fillna(0).astype(int)

    bowl_grp = (
        main_deliv.groupby(["match_id", "bowler_id", "bowling_team", "batting_team"], as_index=False)
        .agg(
            balls_bowled=("legal_ball", "sum"),
            runs_conceded=("bowler_runs", "sum"),
            wickets_taken=("bowler_wicket", "sum"),
        )
        .rename(columns={"bowler_id": "player_id", "bowling_team": "team_name", "batting_team": "opponent"})
    )

    pms = pd.merge(
        bat_grp,
        bowl_grp,
        on=["match_id", "player_id", "team_name", "opponent"],
        how="outer",
    )
    for col in ["runs_scored", "balls_faced", "fours", "sixes", "dismissed", "balls_bowled", "runs_conceded", "wickets_taken"]:
        pms[col] = pms[col].fillna(0).astype(int)

    match_meta = matches_df[["match_id", "season_id", "match_date", "venue_name"]]
    pms = pms.merge(match_meta, on="match_id", how="left")
    return pms


def compute_player_season_stats(pms_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate player_match_stats into player_season_stats."""
    pms_df = pms_df.copy()
    pms_df["batted"] = (pms_df["balls_faced"] > 0) | (pms_df["runs_scored"] > 0) | (pms_df["dismissed"] > 0)

    grp = pms_df.groupby(["season_id", "player_id", "team_name"], as_index=False).agg(
        matches=("match_id", "nunique"),
        innings_batted=("batted", "sum"),
        runs=("runs_scored", "sum"),
        balls_faced=("balls_faced", "sum"),
        dismissals=("dismissed", "sum"),
        highest_score=("runs_scored", "max"),
        fours=("fours", "sum"),
        sixes=("sixes", "sum"),
        balls_bowled=("balls_bowled", "sum"),
        runs_conceded=("runs_conceded", "sum"),
        wickets=("wickets_taken", "sum"),
    )

    grp["batting_avg"] = grp.apply(lambda r: safe_div(r["runs"], r["dismissals"]), axis=1)
    grp["strike_rate"] = grp.apply(lambda r: safe_div(r["runs"], r["balls_faced"], 100.0), axis=1)
    grp["bowling_avg"] = grp.apply(lambda r: safe_div(r["runs_conceded"], r["wickets"]), axis=1)
    grp["bowling_sr"] = grp.apply(lambda r: safe_div(r["balls_bowled"], r["wickets"]), axis=1)
    grp["economy"] = grp.apply(lambda r: safe_div(r["runs_conceded"], r["balls_bowled"], 6.0), axis=1)
    return grp
