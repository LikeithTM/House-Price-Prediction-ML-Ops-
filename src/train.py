"""Training, evaluation, serialization, and quality gate for the house price model."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.datasets import fetch_california_housing
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split

from src.config import (
    METRICS_PATH,
    MODEL_PATH,
    R2_THRESHOLD,
    RANDOM_SEED,
    TEST_SIZE,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def load_dataset() -> tuple[pd.DataFrame, pd.Series]:
    """Load the California Housing dataset as a feature DataFrame and target Series."""
    dataset = fetch_california_housing(as_frame=True)
    return dataset.data, dataset.target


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

    model = HistGradientBoostingRegressor(
        max_iter=200,
        learning_rate=0.1,
        max_depth=8,
        random_state=RANDOM_SEED,
    )
    model.fit(x_train, y_train)

    predictions = model.predict(x_test)
    r2 = float(r2_score(predictions, y_test))
    rmse = float(root_mean_squared_error(y_test, predictions))

    metrics: dict[str, float] = {
        "r2_score": round(r2, 4),
        "rmse": round(rmse, 4),
        "r2_threshold": r2_threshold,
    }
    logger.info("Evaluation metrics: R2=%.4f, RMSE=%.4f", r2, rmse)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, model_path)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    validate_metrics(rmse, threshold=r2_threshold)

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
