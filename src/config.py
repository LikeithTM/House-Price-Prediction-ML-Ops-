"""Centralized configuration constants for the House Price Prediction pipeline."""

from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
MODELS_DIR: Path = BASE_DIR / "models"
MODEL_PATH: Path = MODELS_DIR / "model.joblib"
METRICS_PATH: Path = MODELS_DIR / "metrics.json"

R2_THRESHOLD: float = 0.80
RANDOM_SEED: int = 42
TEST_SIZE: float = 0.20
PRICE_UNIT_MULTIPLIER: float = 100_000.0

FEATURE_NAMES: tuple[str, ...] = (
    "MedInc",
    "HouseAge",
    "AveRooms",
    "AveBedrms",
    "Population",
    "AveOccup",
    "Latitude",
    "Longitude",
)
