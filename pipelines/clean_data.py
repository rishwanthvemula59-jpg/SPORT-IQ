"""Data cleaning and quality reporting for SportIQ."""
from datetime import datetime, timezone
from typing import Dict, Tuple
import pandas as pd


def clean_cricket_dataframes(
    matches_df: pd.DataFrame,
    innings_df: pd.DataFrame,
    deliveries_df: pd.DataFrame,
    parse_quality: Dict[str, int],
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict]:
    """Clean parsed DataFrames without dropping legitimate repeated delivery scores."""
    missing_handled = int(matches_df["city"].isna().sum())
    matches_df["city"] = matches_df["city"].fillna("Unknown")
    matches_df["winner"] = matches_df["winner"].fillna("No Result")

    # Check exact duplicate deliveries using composite identity
    dup_mask = deliveries_df.duplicated(
        subset=["match_id", "innings_number", "over_number", "ball_number"],
        keep="first",
    )
    duplicate_deliveries = int(dup_mask.sum())
    if duplicate_deliveries > 0:
        deliveries_df = deliveries_df.loc[~dup_mask].copy()

    # Ensure numeric types
    for col in ["runs_batter", "runs_extras", "runs_total", "wides", "noballs", "byes", "legbyes", "is_wicket"]:
        deliveries_df[col] = pd.to_numeric(deliveries_df[col], errors="coerce").fillna(0).astype(int)

    report = {
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "total_files": parse_quality.get("total_files", 0),
        "valid_matches": int(len(matches_df)),
        "invalid_files": parse_quality.get("invalid_files", 0),
        "unsupported_formats": parse_quality.get("unsupported_formats", 0),
        "duplicate_deliveries": duplicate_deliveries,
        "missing_values_handled": missing_handled,
    }
    return matches_df, innings_df, deliveries_df, report
