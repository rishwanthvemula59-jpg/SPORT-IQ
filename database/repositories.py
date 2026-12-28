"""Indexed data access repositories for SportIQ."""
from functools import lru_cache
from typing import Dict, List, Optional
import pandas as pd

from config import (
    DB_PATH,
    DELIVERIES_PARQUET,
    MATCHES_PARQUET,
    PLAYER_FEATURES_PARQUET,
    PLAYER_MATCH_STATS_PARQUET,
    PLAYER_SEASON_STATS_PARQUET,
)
from database.connection import get_sqlite_connection


def is_data_ready() -> bool:
    """Check if processed SQLite database exists."""
    return DB_PATH.exists()


@lru_cache(maxsize=1)
def get_dataset_summary() -> Dict:
    """Return dataset metadata row."""
    if not DB_PATH.exists():
        return {}
    conn = get_sqlite_connection()
    try:
        row = conn.execute("SELECT * FROM datasets LIMIT 1").fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_seasons() -> List[str]:
    """Return sorted list of available seasons (descending)."""
    if not DB_PATH.exists():
        return []
    conn = get_sqlite_connection()
    try:
        rows = conn.execute("SELECT season_id FROM seasons ORDER BY year DESC").fetchall()
        return [r["season_id"] for r in rows]
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_teams() -> List[str]:
    """Return sorted list of normalized team names."""
    if not DB_PATH.exists():
        return []
    conn = get_sqlite_connection()
    try:
        rows = conn.execute("SELECT team_name FROM teams ORDER BY team_name").fetchall()
        return [r["team_name"] for r in rows]
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_venues() -> List[str]:
    """Return sorted list of normalized venues."""
    if not DB_PATH.exists():
        return []
    conn = get_sqlite_connection()
    try:
        rows = conn.execute("SELECT venue_name FROM venues ORDER BY venue_name").fetchall()
        return [r["venue_name"] for r in rows]
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_players_df() -> pd.DataFrame:
    """Return players table as DataFrame."""
    if not DB_PATH.exists():
        return pd.DataFrame(columns=["player_id", "player_name", "role"])
    conn = get_sqlite_connection()
    try:
        return pd.read_sql_query("SELECT * FROM players ORDER BY player_name", conn)
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_matches_df() -> pd.DataFrame:
    """Load matches from SQLite (zero pyarrow dependency)."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = get_sqlite_connection()
    try:
        return pd.read_sql_query("SELECT * FROM matches", conn)
    finally:
        conn.close()


@lru_cache(maxsize=1)
def get_player_season_stats_df() -> pd.DataFrame:
    """Load player_season_stats from SQLite."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = get_sqlite_connection()
    try:
        pss = pd.read_sql_query("SELECT * FROM player_season_stats", conn)
    finally:
        conn.close()
    players = get_players_df()[["player_id", "player_name", "role"]]
    return pss.merge(players, on="player_id", how="left")


@lru_cache(maxsize=1)
def get_player_match_stats_df() -> pd.DataFrame:
    """Load player_match_stats from SQLite."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = get_sqlite_connection()
    try:
        pms = pd.read_sql_query("SELECT * FROM player_match_stats", conn)
    finally:
        conn.close()
    players = get_players_df()[["player_id", "player_name", "role"]]
    return pms.merge(players, on="player_id", how="left")


@lru_cache(maxsize=1)
def get_player_features_df() -> pd.DataFrame:
    """Load player_features from SQLite."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = get_sqlite_connection()
    try:
        pf = pd.read_sql_query("SELECT * FROM player_features", conn)
    finally:
        conn.close()
    players = get_players_df()
    pcols = [c for c in ["player_id", "player_name", "role", "is_overseas"] if c in players.columns]
    return pf.merge(players[pcols], on="player_id", how="left")


def get_match_deliveries(match_id: str) -> pd.DataFrame:
    """Load deliveries for a single match efficiently from indexed SQLite table."""
    if not DB_PATH.exists():
        return pd.DataFrame()
    conn = get_sqlite_connection()
    try:
        return pd.read_sql_query(
            "SELECT * FROM deliveries WHERE match_id = ?",
            conn,
            params=(match_id,),
        )
    finally:
        conn.close()


def get_data_quality_report() -> Dict:
    """Return latest data quality report."""
    if not DB_PATH.exists():
        return {}
    conn = get_sqlite_connection()
    try:
        row = conn.execute("SELECT * FROM data_quality_reports ORDER BY rowid DESC LIMIT 1").fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()
