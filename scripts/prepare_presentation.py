"""Prepare SportIQ for offline college presentation."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import METADATA_DATA_DIR
from database.repositories import (
    get_dataset_summary,
    get_matches_df,
    get_player_features_df,
    get_player_season_stats_df,
    is_data_ready,
)
from scripts.verify_project import main as verify_main


def main() -> int:
    if verify_main() != 0:
        return 1
    # Warm caches
    summary = get_dataset_summary()
    _ = get_matches_df()
    _ = get_player_season_stats_df()
    _ = get_player_features_df()

    report = {
        "offline_ready": True,
        "matches": summary.get("matches_count", 0),
        "deliveries": summary.get("deliveries_count", 0),
        "players": summary.get("players_count", 0),
        "seasons": summary.get("seasons_count", 0),
    }
    with open(METADATA_DATA_DIR / "offline_readiness_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("[OK] Offline presentation readiness verified and report saved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
