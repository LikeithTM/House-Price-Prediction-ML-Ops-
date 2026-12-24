"""Training, evaluation, serialization, and quality gate for the India house price model."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder

from src.config import (
    CATEGORICAL_FEATURES,
    FEATURE_NAMES,
    METRICS_PATH,
    MODEL_PATH,
    NUMERIC_FEATURES,
    R2_THRESHOLD,
    RANDOM_SEED,
    SAMPLES_PER_CITY,
    TEST_SIZE,
)
from src.india_data import (
    CITIES,
    FURNISHING_OPTIONS,
    LOCALITY_ZONES,
    PROPERTY_TYPES,
    estimate_base_price_lakhs,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

BHK_AREA_RANGES: dict[int, tuple[float, float]] = {
    1: (400.0, 750.0),
    2: (750.0, 1400.0),
    3: (1150.0, 2250.0),
    4: (1800.0, 3600.0),
    5: (2500.0, 5000.0),
    6: (3200.0, 6500.0),
}


def load_dataset(
    samples_per_city: int = SAMPLES_PER_CITY,
    random_seed: int = RANDOM_SEED,
) -> tuple[pd.DataFrame, pd.Series]:
    """Generate a reproducible benchmark-calibrated Indian residential housing dataset."""
    rng = np.random.default_rng(random_seed)
    rows: list[dict[str, object]] = []
    targets: list[float] = []

    bhk_choices = np.array([1, 2, 3, 4, 5, 6])
    bhk_probs = np.array([0.10, 0.30, 0.34, 0.16, 0.06, 0.04])
    type_probs = np.array([0.55, 0.14, 0.21, 0.10])
    zone_probs = np.array([0.24, 0.48, 0.28])
    furnish_probs = np.array([0.32, 0.44, 0.24])

    for city in CITIES:
        for _ in range(samples_per_city):
            property_type = str(rng.choice(PROPERTY_TYPES, p=type_probs))
            locality_zone = str(rng.choice(LOCALITY_ZONES, p=zone_probs))
            furnishing = str(rng.choice(FURNISHING_OPTIONS, p=furnish_probs))

            bhk = int(rng.choice(bhk_choices, p=bhk_probs))
            min_area, max_area = BHK_AREA_RANGES[bhk]
            if property_type == "Villa":
                min_area *= 1.25
                max_area *= 1.45
            area_sqft = float(np.round(rng.uniform(min_area, max_area), 0))

            bathrooms = int(np.clip(bhk + rng.choice([-1, 0, 1], p=[0.18, 0.56, 0.26]), 1, 6))
            property_age = int(np.clip(np.round(rng.exponential(scale=8.5)), 0, 45))

            if property_type == "Apartment":
                floor_number = int(rng.integers(0, 32))
            elif property_type == "Builder Floor":
                floor_number = int(rng.integers(0, 5))
            else:
                floor_number = int(rng.integers(0, 3))

            parking_spaces = int(rng.choice([0, 1, 2, 3, 4], p=[0.10, 0.46, 0.30, 0.10, 0.04]))
            gated_prob = 0.65 if city.tier == "Tier 1" else (0.48 if city.tier == "Tier 2" else 0.30)
            gated_community = int(rng.random() < gated_prob)
            metro_prob = 0.62 if city.has_metro else 0.12
            near_metro = int(rng.random() < metro_prob)

            base_price_lakhs = estimate_base_price_lakhs(
                city_info=city,
                property_type=property_type,
                locality_zone=locality_zone,
                area_sqft=area_sqft,
                bhk=bhk,
                bathrooms=bathrooms,
                property_age=property_age,
                furnishing=furnishing,
                floor_number=floor_number,
                parking_spaces=parking_spaces,
                gated_community=bool(gated_community),
                near_metro=bool(near_metro),
            )
            noise_factor = float(np.clip(rng.normal(1.0, 0.045), 0.82, 1.18))
            price_lakhs = round(base_price_lakhs * noise_factor, 2)

            rows.append(
                {
                    "state": city.state,
                    "city": city.name,
                    "property_type": property_type,
                    "locality_zone": locality_zone,
                    "furnishing": furnishing,
                    "latitude": city.latitude,
                    "longitude": city.longitude,
                    "area_sqft": area_sqft,
                    "bhk": bhk,
                    "bathrooms": bathrooms,
                    "property_age": property_age,
                    "floor_number": floor_number,
                    "parking_spaces": parking_spaces,
                    "gated_community": gated_community,
                    "near_metro": near_metro,
                }
            )
            targets.append(price_lakhs)

    features = pd.DataFrame(rows, columns=list(FEATURE_NAMES))
    target = pd.Series(targets, name="price_lakhs", dtype=float)
    return features, target


def build_model() -> TransformedTargetRegressor:
    """Construct the preprocessing and HistGradientBoostingRegressor pipeline."""
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "cat",
                OrdinalEncoder(
                    handle_unknown="use_encoded_value",
                    unknown_value=np.nan,
                ),
                list(CATEGORICAL_FEATURES),
            ),
            ("num", "passthrough", list(NUMERIC_FEATURES)),
        ]
    )
    regressor = HistGradientBoostingRegressor(
        max_iter=300,
        learning_rate=0.07,
        max_depth=8,
        min_samples_leaf=18,
        categorical_features=list(range(len(CATEGORICAL_FEATURES))),
        random_state=RANDOM_SEED,
    )
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", regressor),
        ]
    )
    return TransformedTargetRegressor(
        regressor=pipeline,
        func=np.log1p,
        inverse_func=np.expm1,
    )


def validate_metrics(r2: float, threshold: float = R2_THRESHOLD) -> None:
    """Enforce the model quality gate based on the R2 score.

    Raises:
        ValueError: If the achieved R2 score is strictly below the configured threshold.
    """
    if r2 < threshold:
        raise ValueError(
            f"Model quality gate failed: R2 score {r2:.4f} is below threshold {threshold:.2f}."
        )


def train_and_evaluate(
    model_path: Path = MODEL_PATH,
    metrics_path: Path = METRICS_PATH,
    r2_threshold: float = R2_THRESHOLD,
) -> dict[str, float]:
    """Train the regressor, evaluate metrics, enforce quality gate, and persist artifacts."""
    features, target = load_dataset()
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=TEST_SIZE,
        random_state=RANDOM_SEED,
    )

    model = build_model()
    model.fit(x_train, y_train)

    predictions = model.predict(x_test)
    r2 = float(r2_score(y_test, predictions))
    rmse_lakhs = float(root_mean_squared_error(y_test, predictions))

    metrics: dict[str, float] = {
        "r2_score": round(r2, 4),
        "rmse": round(rmse_lakhs, 4),
        "r2_threshold": r2_threshold,
        "dataset_rows": float(len(features)),
    }
    logger.info(
        "Evaluation metrics (INR Lakhs): R2=%.4f, RMSE=%.4f Lakhs (%d rows)",
        r2,
        rmse_lakhs,
        len(features),
    )

    validate_metrics(r2, threshold=r2_threshold)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, model_path)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    logger.info("Saved model to %s and metrics to %s", model_path, metrics_path)
    return metrics


def main() -> int:
    """CLI entrypoint for training and validating the model."""
    try:
        train_and_evaluate()
    except ValueError as exc:
        logger.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
