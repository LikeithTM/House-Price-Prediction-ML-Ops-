"""Centralized configuration constants for the India House Price Prediction pipeline."""

from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
MODELS_DIR: Path = BASE_DIR / "models"
STATIC_DIR: Path = BASE_DIR / "static"
MODEL_PATH: Path = MODELS_DIR / "model.joblib"
METRICS_PATH: Path = MODELS_DIR / "metrics.json"

R2_THRESHOLD: float = 0.80
RANDOM_SEED: int = 42
TEST_SIZE: float = 0.20
SAMPLES_PER_CITY: int = 140
LAKH_TO_INR: float = 100_000.0

CATEGORICAL_FEATURES: tuple[str, ...] = (
    "state",
    "city",
    "property_type",
    "locality_zone",
    "furnishing",
)

NUMERIC_FEATURES: tuple[str, ...] = (
    "latitude",
    "longitude",
    "area_sqft",
    "bhk",
    "bathrooms",
    "property_age",
    "floor_number",
    "parking_spaces",
    "gated_community",
    "near_metro",
)

FEATURE_NAMES: tuple[str, ...] = CATEGORICAL_FEATURES + NUMERIC_FEATURES
