"""Integration tests for the FastAPI inference endpoints."""
##everything is fixed
from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.train import train_and_evaluate

VALID_HOUSE_PAYLOAD: dict[str, float] = {
    "MedInc": 8.3252,
    "HouseAge": 41.0,
    "AveRooms": 6.984127,
    "AveBedrms": 1.02381,
    "Population": 322.0,
    "AveOccup": 2.555556,
    "Latitude": 37.88,
    "Longitude": -122.23,
}


@pytest.fixture(scope="module")
def trained_model_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Train a model once per test module so API tests are self-contained."""
    model_dir = tmp_path_factory.mktemp("models")
    model_path = model_dir / "model.joblib"
    metrics_path = model_dir / "metrics.json"
    train_and_evaluate(model_path=model_path, metrics_path=metrics_path)
    return model_path


@pytest.fixture()
def client(trained_model_path: Path) -> Iterator[TestClient]:
    """Provide a FastAPI TestClient backed by a loaded model."""
    app = create_app(model_path=trained_model_path)
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint_returns_healthy(client: TestClient) -> None:
    """GET /health should return 200 and indicate the model is loaded."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "model_loaded": True}


def test_predict_endpoint_returns_positive_price(client: TestClient) -> None:
    """POST /predict with valid input should return HTTP 200 and a positive USD price."""
    response = client.post("/predict", json=VALID_HOUSE_PAYLOAD)
    assert response.status_code == 200
    body = response.json()
    assert "predicted_price_usd" in body
    assert isinstance(body["predicted_price_usd"], float)
    assert body["predicted_price_usd"] > 0


def test_predict_endpoint_rejects_invalid_input(client: TestClient) -> None:
    """POST /predict with invalid values or missing fields should return HTTP 422."""
    invalid_payload = dict(VALID_HOUSE_PAYLOAD)
    invalid_payload["MedInc"] = -5.0
    response = client.post("/predict", json=invalid_payload)
    assert response.status_code == 422

    incomplete_payload = {"MedInc": 5.0}
    missing_response = client.post("/predict", json=incomplete_payload)
    assert missing_response.status_code == 422


def test_missing_model_handled_gracefully(tmp_path: Path) -> None:
    """Service should start gracefully without a model and return 503 on /predict."""
    app = create_app(model_path=tmp_path / "nonexistent.joblib")
    with TestClient(app) as degraded_client:
        health_response = degraded_client.get("/health")
        assert health_response.status_code == 200
        assert health_response.json() == {"status": "degraded", "model_loaded": False}

        predict_response = degraded_client.post("/predict", json=VALID_HOUSE_PAYLOAD)
        assert predict_response.status_code == 503
