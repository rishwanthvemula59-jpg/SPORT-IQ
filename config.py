"""Central configuration for SportIQ."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
METADATA_DATA_DIR = DATA_DIR / "metadata"
EXPORTS_DATA_DIR = DATA_DIR / "exports"

MODELS_DIR = BASE_DIR / "models"
TRAINED_MODELS_DIR = MODELS_DIR / "trained"
MODEL_METADATA_DIR = MODELS_DIR / "metadata"

ASSETS_DIR = BASE_DIR / "assets"
PERMITTED_IMAGES_DIR = ASSETS_DIR / "permitted_images"
FONTS_DIR = ASSETS_DIR / "fonts"

DOCS_DIR = BASE_DIR / "documentation"

DB_PATH = PROCESSED_DATA_DIR / "sportiq.db"
DELIVERIES_PARQUET = PROCESSED_DATA_DIR / "deliveries.parquet"
MATCHES_PARQUET = PROCESSED_DATA_DIR / "matches.parquet"
PLAYER_MATCH_STATS_PARQUET = PROCESSED_DATA_DIR / "player_match_stats.parquet"
PLAYER_SEASON_STATS_PARQUET = PROCESSED_DATA_DIR / "player_season_stats.parquet"
PLAYER_FEATURES_PARQUET = PROCESSED_DATA_DIR / "player_features.parquet"

CRICSHEET_IPL_JSON_URL = "https://cricsheet.org/downloads/ipl_json.zip"
RAW_ZIP_PATH = RAW_DATA_DIR / "ipl_json.zip"
RAW_EXTRACTED_DIR = RAW_DATA_DIR / "ipl_json"

RANDOM_SEED = 42
SEASON_FILTER = "2026"
APP_HOST = "127.0.0.1"
APP_PORT = 8050

for _d in [
    RAW_DATA_DIR,
    PROCESSED_DATA_DIR,
    METADATA_DATA_DIR,
    EXPORTS_DATA_DIR,
    TRAINED_MODELS_DIR,
    MODEL_METADATA_DIR,
    PERMITTED_IMAGES_DIR,
    FONTS_DIR,
    DOCS_DIR,
]:
    try:
        _d.mkdir(parents=True, exist_ok=True)
    except OSError:
        # Read-only serverless filesystems (e.g., Vercel) already bundle required assets.
        pass
