"""Integration tests for the India House Price Prediction FastAPI endpoints."""

from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.india_data import CITIES, STATES_AND_CITIES
from src.train import train_and_evaluate

VALID_HOUSE_PAYLOAD: dict[str, object] = {
    "state": "Karnataka",
    "city": "Bengaluru",
    "property_type": "Apartment",
    "locality_zone": "Mid-Range Residential",
    "area_sqft": 1500.0,
    "bhk": 3,
    "bathrooms": 3,
    "property_age": 3,
    "furnishing": "Semi-Furnished",
    "floor_number": 8,
    "parking_spaces": 1,
    "gated_community": True,
    "near_metro": True,
}


@pytest.fixture(scope="module")
def trained_artifacts(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    """Train a model once per test module so API tests are self-contained."""
    model_dir = tmp_path_factory.mktemp("models")
    model_path = model_dir / "model.joblib"
    metrics_path = model_dir / "metrics.json"
    train_and_evaluate(model_path=model_path, metrics_path=metrics_path)
    return model_path, metrics_path


@pytest.fixture()
def client(trained_artifacts: tuple[Path, Path]) -> Iterator[TestClient]:
    """Provide a FastAPI TestClient backed by a loaded model and metrics."""
    model_path, metrics_path = trained_artifacts
    app = create_app(model_path=model_path, metrics_path=metrics_path)
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint_returns_healthy(client: TestClient) -> None:
    """GET /health should return 200 and indicate the model is loaded."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "model_loaded": True}


def test_locations_endpoint_returns_states_and_cities(client: TestClient) -> None:
    """GET /locations should expose cascading Indian states and cities plus options."""
    response = client.get("/locations")
    assert response.status_code == 200
    body = response.json()
    assert len(body["states"]) == len(STATES_AND_CITIES)
    assert "Maharashtra" in body["states"]
    maharashtra_cities = [city["name"] for city in body["states"]["Maharashtra"]]
    assert "Mumbai" in maharashtra_cities
    assert "Pune" in maharashtra_cities
    assert "Apartment" in body["property_types"]
    assert "Prime / Central" in body["locality_zones"]
    assert "Semi-Furnished" in body["furnishing_options"]


def test_predict_endpoint_returns_realistic_inr_price(client: TestClient) -> None:
    """POST /predict should return positive INR pricing and market metadata."""
    response = client.post("/predict", json=VALID_HOUSE_PAYLOAD)
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "Karnataka"
    assert body["city"] == "Bengaluru"
    assert body["market_tier"] == "Tier 1"
    assert body["predicted_price_inr"] > 5_000_000  # > ₹50 Lakh for 1500 sq ft Bengaluru 3BHK
    assert body["estimated_low_inr"] < body["predicted_price_inr"] < body["estimated_high_inr"]
    assert body["price_per_sqft_inr"] > 0

    mumbai_payload = dict(VALID_HOUSE_PAYLOAD, state="Maharashtra", city="Mumbai")
    mumbai_resp = client.post("/predict", json=mumbai_payload)
    assert mumbai_resp.status_code == 200
    assert mumbai_resp.json()["predicted_price_inr"] > body["predicted_price_inr"]


def test_predict_endpoint_rejects_invalid_input(client: TestClient) -> None:
    """POST /predict with bad state, mismatched city, bad area, or missing fields returns 422."""
    bad_state = dict(VALID_HOUSE_PAYLOAD, state="Atlantis", city="Mumbai")
    assert client.post("/predict", json=bad_state).status_code == 422

    mismatched_city = dict(VALID_HOUSE_PAYLOAD, state="Karnataka", city="Mumbai")
    assert client.post("/predict", json=mismatched_city).status_code == 422

    bad_area = dict(VALID_HOUSE_PAYLOAD, area_sqft=-100)
    assert client.post("/predict", json=bad_area).status_code == 422

    missing_fields = {"state": "Karnataka"}
    assert client.post("/predict", json=missing_fields).status_code == 422


def test_missing_model_handled_gracefully(tmp_path: Path) -> None:
    """Service should start gracefully without a model and return 503 on /predict."""
    app = create_app(
        model_path=tmp_path / "nonexistent.joblib",
        metrics_path=tmp_path / "nonexistent.json",
    )
    with TestClient(app) as degraded_client:
        health_response = degraded_client.get("/health")
        assert health_response.status_code == 200
        assert health_response.json() == {"status": "degraded", "model_loaded": False}

        predict_response = degraded_client.post("/predict", json=VALID_HOUSE_PAYLOAD)
        assert predict_response.status_code == 503


def test_model_info_endpoint_returns_metrics(client: TestClient) -> None:
    """GET /model-info should expose loaded state, evaluation metrics, and India coverage."""
    response = client.get("/model-info")
    assert response.status_code == 200
    body = response.json()
    assert body["model_loaded"] is True
    assert isinstance(body["r2_score"], float)
    assert isinstance(body["rmse"], float)
    assert body["states_count"] == len(STATES_AND_CITIES)
    assert body["cities_count"] == len(CITIES)
    assert body["currency"] == "INR"


def test_model_info_handles_missing_metrics(
    trained_artifacts: tuple[Path, Path], tmp_path: Path
) -> None:
    """GET /model-info should gracefully return null metrics when metrics.json is absent."""
    model_path, _ = trained_artifacts
    app = create_app(model_path=model_path, metrics_path=tmp_path / "missing_metrics.json")
    with TestClient(app) as test_client:
        response = test_client.get("/model-info")
        assert response.status_code == 200
        body = response.json()
        assert body["model_loaded"] is True
        assert body["r2_score"] is None
        assert body["rmse"] is None
        assert body["dataset_rows"] is None


def test_frontend_and_static_assets_served(client: TestClient) -> None:
    """GET / and /static assets should serve the interactive India frontend."""
    index_response = client.get("/")
    assert index_response.status_code == 200
    assert "text/html" in index_response.headers["content-type"]
    assert "India Home Valuator" in index_response.text

    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_missing_frontend_returns_404(
    trained_artifacts: tuple[Path, Path], tmp_path: Path
) -> None:
    """GET / should return 404 when the static directory is missing."""
    model_path, metrics_path = trained_artifacts
    app = create_app(
        model_path=model_path,
        metrics_path=metrics_path,
        static_dir=tmp_path / "missing_static",
    )
    with TestClient(app) as test_client:
        assert test_client.get("/").status_code == 404
