"""End-to-end data acquisition, cleaning, statistics, and database setup."""
import json
import logging
import sys
from pathlib import Path

import pandas as pd

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import (
    DELIVERIES_PARQUET,
    MATCHES_PARQUET,
    METADATA_DATA_DIR,
    PLAYER_FEATURES_PARQUET,
    PLAYER_MATCH_STATS_PARQUET,
    PLAYER_SEASON_STATS_PARQUET,
    SEASON_FILTER,
)
from database.connection import get_sqlalchemy_engine
from database.schema import init_database
from pipelines.calculate_stats import compute_player_match_stats, compute_player_season_stats
from pipelines.clean_data import clean_cricket_dataframes
from pipelines.download_data import acquire_ipl_data
from pipelines.feature_engineering import compute_player_features
from pipelines.parse_matches import TEAM_SHORT_NAMES, parse_all_matches

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def run_setup(force_download: bool = False) -> None:
    logger.info("Step 1: Acquiring Cricsheet IPL JSON dataset...")
    source_meta = acquire_ipl_data(force_download=force_download)

    logger.info("Step 2: Parsing IPL JSON match files...")
    matches, innings_list, deliveries, player_registry, parse_quality = parse_all_matches()

    matches_df = pd.DataFrame(matches)
    innings_df = pd.DataFrame(innings_list)
    deliveries_df = pd.DataFrame(deliveries)

    if SEASON_FILTER:
        logger.info("Filtering dataset to IPL Season %s only...", SEASON_FILTER)
        matches_df = matches_df[matches_df["season_id"] == SEASON_FILTER].copy()
        valid_match_ids = set(matches_df["match_id"].unique())
        innings_df = innings_df[innings_df["match_id"].isin(valid_match_ids)].copy()
        deliveries_df = deliveries_df[deliveries_df["match_id"].isin(valid_match_ids)].copy()
        active_pids = (
            set(deliveries_df["batter_id"].unique())
            | set(deliveries_df["bowler_id"].unique())
            | set(deliveries_df["non_striker_id"].unique())
        )
        player_registry = {pid: name for pid, name in player_registry.items() if pid in active_pids}

    logger.info("Step 3: Cleaning data and generating quality report...")
    matches_df, innings_df, deliveries_df, quality_report = clean_cricket_dataframes(
        matches_df, innings_df, deliveries_df, parse_quality
    )

    logger.info("Step 4: Computing player match & season statistics...")
    pms_df = compute_player_match_stats(deliveries_df, matches_df)
    pss_df = compute_player_season_stats(pms_df)
    pf_df = compute_player_features(pms_df, deliveries_df)

    logger.info("Step 5: Saving Parquet files...")
    matches_df.to_parquet(MATCHES_PARQUET, index=False)
    deliveries_df.to_parquet(DELIVERIES_PARQUET, index=False)
    pms_df.to_parquet(PLAYER_MATCH_STATS_PARQUET, index=False)
    pss_df.to_parquet(PLAYER_SEASON_STATS_PARQUET, index=False)
    pf_df.to_parquet(PLAYER_FEATURES_PARQUET, index=False)

    logger.info("Step 6: Initializing SQLite database and loading normalized tables...")
    init_database()
    engine = get_sqlalchemy_engine()

    # Players
    players_df = pd.DataFrame(
        [{"player_id": pid, "player_name": pname} for pid, pname in player_registry.items()]
    )
    # Infer basic role from career stats
    pf_role = pf_df[["player_id", "runs", "wickets"]].copy()
    def _infer_role(row):
        if row["runs"] >= 80 and row["wickets"] >= 4:
            return "All-Rounder"
        if row["wickets"] >= 4 and row["runs"] < 80:
            return "Bowler"
        if row["runs"] >= 80:
            return "Batter"
        return "Squad Player"
    pf_role["role"] = pf_role.apply(_infer_role, axis=1)
    players_df = players_df.merge(pf_role[["player_id", "role"]], on="player_id", how="left")
    players_df["role"] = players_df["role"].fillna("Squad Player")

    # Seasons
    seasons_df = (
        matches_df.groupby("season_id", as_index=False)
        .agg(matches_count=("match_id", "count"))
    )
    seasons_df["year"] = seasons_df["season_id"].astype(int)

    # Teams
    all_teams = sorted(set(matches_df["team1"]).union(set(matches_df["team2"])))
    teams_df = pd.DataFrame(
        [{"team_name": t, "short_name": TEAM_SHORT_NAMES.get(t, t[:3].upper())} for t in all_teams]
    )

    # Venues
    venues_df = (
        matches_df[["venue_name", "city"]]
        .drop_duplicates(subset=["venue_name"])
        .reset_index(drop=True)
    )

    # Datasets metadata
    datasets_df = pd.DataFrame(
        [
            {
                "source_name": source_meta["source_name"],
                "source_url": source_meta["source_url"],
                "download_date": source_meta["download_date"],
                "file_size_bytes": source_meta["file_size_bytes"],
                "matches_count": int(len(matches_df)),
                "deliveries_count": int(len(deliveries_df)),
                "players_count": int(len(players_df)),
                "seasons_count": int(len(seasons_df)),
                "venues_count": int(len(venues_df)),
                "teams_count": int(len(teams_df)),
                "earliest_match": str(matches_df["match_date"].min()),
                "latest_match": str(matches_df["match_date"].max()),
                "status": "VALIDATED",
            }
        ]
    )

    with engine.begin() as conn:
        datasets_df.to_sql("datasets", conn, if_exists="replace", index=False)
        players_df.to_sql("players", conn, if_exists="replace", index=False)
        seasons_df.to_sql("seasons", conn, if_exists="replace", index=False)
        teams_df.to_sql("teams", conn, if_exists="replace", index=False)
        venues_df.to_sql("venues", conn, if_exists="replace", index=False)
        matches_df.to_sql("matches", conn, if_exists="replace", index=False)
        innings_df.to_sql("innings", conn, if_exists="replace", index=False)
        pms_df.to_sql("player_match_stats", conn, if_exists="replace", index=False)
        pss_df.to_sql("player_season_stats", conn, if_exists="replace", index=False)
        pf_df.to_sql("player_features", conn, if_exists="replace", index=False)

        qr_df = pd.DataFrame([{**quality_report, "report_json": json.dumps(quality_report)}])
        qr_df.to_sql("data_quality_reports", conn, if_exists="replace", index=False)

    with open(METADATA_DATA_DIR / "data_quality_report.json", "w", encoding="utf-8") as f:
        json.dump(quality_report, f, indent=2)

    logger.info(
        "Setup complete! %d matches, %d deliveries, %d players, %d seasons.",
        len(matches_df),
        len(deliveries_df),
        len(players_df),
        len(seasons_df),
    )


if __name__ == "__main__":
    run_setup()
