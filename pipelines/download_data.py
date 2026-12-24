"""Download and extract authentic Cricsheet IPL JSON archive."""
import json
import logging
import zipfile
from datetime import datetime, timezone
from pathlib import Path
import requests
from tenacity import retry, stop_after_attempt, wait_exponential

from config import (
    CRICSHEET_IPL_JSON_URL,
    METADATA_DATA_DIR,
    RAW_EXTRACTED_DIR,
    RAW_ZIP_PATH,
)

logger = logging.getLogger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def _download_zip(url: str, dest: Path) -> None:
    """Download ZIP archive with bounded retries."""
    logger.info("Downloading Cricsheet IPL JSON archive from %s", url)
    resp = requests.get(url, stream=True, timeout=60)
    resp.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)


def verify_and_extract_zip(zip_path: Path = RAW_ZIP_PATH, extract_dir: Path = RAW_EXTRACTED_DIR) -> dict:
    """Verify ZIP integrity and safely extract JSON files."""
    if not zip_path.exists():
        raise FileNotFoundError(f"Archive not found at {zip_path}")

    if not zipfile.is_zipfile(zip_path):
        raise ValueError(f"File at {zip_path} is not a valid ZIP archive")

    extract_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        bad_file = zf.testzip()
        if bad_file is not None:
            raise ValueError(f"Corrupt member in ZIP archive: {bad_file}")
        json_members = [m for m in zf.namelist() if m.endswith(".json")]
        zf.extractall(extract_dir, members=json_members)

    meta = {
        "source_name": "Cricsheet IPL JSON Archive",
        "source_url": CRICSHEET_IPL_JSON_URL,
        "download_date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "file_size_bytes": zip_path.stat().st_size,
        "extracted_json_files": len(json_members),
    }
    meta_path = METADATA_DATA_DIR / "dataset_source.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return meta


def acquire_ipl_data(force_download: bool = False) -> dict:
    """Download if needed (or use validated local archive) and extract."""
    if force_download or not RAW_ZIP_PATH.exists():
        try:
            _download_zip(CRICSHEET_IPL_JSON_URL, RAW_ZIP_PATH)
        except Exception as exc:
            logger.error("Download failed: %s", exc)
            if not RAW_ZIP_PATH.exists():
                raise RuntimeError(
                    "Unable to download Cricsheet IPL JSON archive and no local copy exists. "
                    "Please place ipl_json.zip in data/raw/."
                ) from exc
    return verify_and_extract_zip(RAW_ZIP_PATH, RAW_EXTRACTED_DIR)
