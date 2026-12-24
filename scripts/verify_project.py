"""Verify SportIQ environment, data, models, and offline readiness."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import MODEL_METADATA_DIR
from database.repositories import get_dataset_summary, is_data_ready


def main() -> int:
    print("=== SportIQ Project Verification ===")
    if not is_data_ready():
        print("[FAIL] Processed dataset or SQLite DB missing. Run `python -m scripts.setup_data`.")
        return 1
    summary = get_dataset_summary()
    print(f"[OK] Dataset ready: {summary.get('matches_count')} matches, {summary.get('deliveries_count')} deliveries, {summary.get('players_count')} players.")

    eval_path = MODEL_METADATA_DIR / "evaluation_results.json"
    if not eval_path.exists():
        print("[FAIL] Trained models metadata missing. Run `python -m scripts.train_models`.")
        return 1
    with open(eval_path, "r", encoding="utf-8") as f:
        ev = json.load(f)
    print(f"[OK] Models verified: {len(ev.get('regression_models', []))} regression, {len(ev.get('classification_models', []))} classification.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
