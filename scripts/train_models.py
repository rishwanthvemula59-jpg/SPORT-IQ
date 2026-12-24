"""CLI script to train and evaluate all SportIQ ML models."""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ml.training import train_all_models

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

if __name__ == "__main__":
    logger.info("Training SportIQ regression and classification models...")
    res = train_all_models()
    logger.info("Training complete! Regression models: %d, Classification models: %d",
                len(res["regression_models"]), len(res["classification_models"]))
