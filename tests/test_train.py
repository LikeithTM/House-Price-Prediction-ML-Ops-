"""Unit tests for the training pipeline and model quality gate."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.config import R2_THRESHOLD
from src.train import main, train_and_evaluate, validate_metrics


def test_train_and_evaluate_creates_artifacts_and_meets_threshold(tmp_path: Path) -> None:
    """Training should persist model.joblib and metrics.json and exceed the R2 threshold."""
    model_path = tmp_path / "model.joblib"
    metrics_path = tmp_path / "metrics.json"

    metrics = train_and_evaluate(model_path=model_path, metrics_path=metrics_path)

    assert model_path.exists()
    assert metrics_path.exists()

    saved_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert saved_metrics["r2_score"] == metrics["r2_score"]
    assert saved_metrics["r2_score"] >= R2_THRESHOLD
    assert saved_metrics["rmse"] > 0


def test_validate_metrics_passes_at_or_above_threshold() -> None:
    """validate_metrics should not raise when R2 meets or exceeds the threshold."""
    validate_metrics(R2_THRESHOLD)
    validate_metrics(0.95)


def test_validate_metrics_raises_below_threshold() -> None:
    """validate_metrics should raise ValueError when R2 is below R2_THRESHOLD."""
    with pytest.raises(ValueError, match="Model quality gate failed"):
        validate_metrics(R2_THRESHOLD - 0.01)


def test_main_returns_zero_on_success(monkeypatch: pytest.MonkeyPatch) -> None:
    """CLI main() should return exit code 0 when training succeeds."""
    monkeypatch.setattr("src.train.train_and_evaluate", lambda: {"r2_score": 0.85, "rmse": 0.45})
    assert main() == 0


def test_main_returns_one_on_quality_gate_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """CLI main() should return exit code 1 when the quality gate raises ValueError."""

    def _fail_training() -> dict[str, float]:
        raise ValueError("Model quality gate failed")

    monkeypatch.setattr("src.train.train_and_evaluate", _fail_training)
    assert main() == 1
