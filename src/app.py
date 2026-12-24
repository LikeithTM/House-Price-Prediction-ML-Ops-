"""FastAPI inference service for India House Price Prediction."""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from src.config import (
    FEATURE_NAMES,
    LAKH_TO_INR,
    METRICS_PATH,
    MODEL_PATH,
    STATIC_DIR,
)
from src.india_data import (
    CITIES,
    FURNISHING_OPTIONS,
    LOCALITY_ZONES,
    PROPERTY_TYPES,
    STATES_AND_CITIES,
    get_city_info,
)

logger = logging.getLogger(__name__)


class HouseFeatures(BaseModel):
    """Input schema representing an Indian residential property."""

    state: str = Field(..., min_length=2, description="Indian state or union territory")
    city: str = Field(..., min_length=2, description="City within the selected state")
    property_type: Literal["Apartment", "Builder Floor", "Independent House", "Villa"] = Field(
        "Apartment", description="Type of residential property"
    )
    locality_zone: Literal[
        "Prime / Central", "Mid-Range Residential", "Suburban / Developing"
    ] = Field("Mid-Range Residential", description="Neighborhood positioning within the city")
    area_sqft: float = Field(..., ge=200, le=15000, description="Built-up area in square feet")
    bhk: int = Field(..., ge=1, le=8, description="Number of bedrooms (BHK)")
    bathrooms: int = Field(..., ge=1, le=8, description="Number of bathrooms")
    property_age: int = Field(..., ge=0, le=80, description="Age of property in years")
    furnishing: Literal["Unfurnished", "Semi-Furnished", "Fully Furnished"] = Field(
        "Semi-Furnished", description="Furnishing status"
    )
    floor_number: int = Field(0, ge=0, le=60, description="Floor number (0 for ground)")
    parking_spaces: int = Field(1, ge=0, le=6, description="Dedicated covered parking spots")
    gated_community: bool = Field(True, description="Whether located in a gated community")
    near_metro: bool = Field(False, description="Whether near a metro/rapid transit station")

    @model_validator(mode="after")
    def validate_state_city_pair(self) -> "HouseFeatures":
        """Ensure the state exists and the selected city belongs to that state."""
        if self.state not in STATES_AND_CITIES:
            raise ValueError(f"Unsupported state '{self.state}'. Use GET /locations for valid options.")
        if get_city_info(self.state, self.city) is None:
            raise ValueError(
                f"City '{self.city}' is not listed under state '{self.state}'. "
                "Use GET /locations for valid state-city pairs."
            )
        return self


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    model_loaded: bool


class PredictionResponse(BaseModel):
    """Prediction response schema denominated in Indian Rupees (INR)."""

    predicted_price_inr: float
    predicted_price_lakhs: float
    estimated_low_inr: float
    estimated_high_inr: float
    price_per_sqft_inr: float
    city_avg_price_per_sqft: int
    market_tier: str
    state: str
    city: str


class ModelInfoResponse(BaseModel):
    """Model metadata and dataset coverage schema."""

    model_loaded: bool
    r2_score: float | None = None
    rmse: float | None = None
    r2_threshold: float | None = None
    dataset_rows: int | None = None
    states_count: int
    cities_count: int
    currency: str


class CityOption(BaseModel):
    """City metadata returned by /locations."""

    name: str
    tier: str
    base_rate_sqft: int
    latitude: float
    longitude: float
    has_metro: bool


class LocationsResponse(BaseModel):
    """Cascading state -> city options and property feature enums."""

    states: dict[str, list[CityOption]]
    property_types: list[str]
    locality_zones: list[str]
    furnishing_options: list[str]


def load_model(model_path: Path = MODEL_PATH) -> Any:
    """Load the serialized model from disk if it exists, otherwise return None."""
    if not model_path.exists():
        logger.error("Model artifact not found at %s. Run 'python -m src.train' first.", model_path)
        return None
    logger.info("Loading model artifact from %s", model_path)
    return joblib.load(model_path)


def load_metrics(metrics_path: Path = METRICS_PATH) -> dict[str, float]:
    """Load saved evaluation metrics JSON from disk if available."""
    if not metrics_path.exists():
        logger.warning("Metrics file not found at %s.", metrics_path)
        return {}
    return json.loads(metrics_path.read_text(encoding="utf-8"))


def create_app(
    model_path: Path = MODEL_PATH,
    metrics_path: Path = METRICS_PATH,
    static_dir: Path = STATIC_DIR,
) -> FastAPI:
    """Create and configure the FastAPI application instance."""

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
        fastapi_app.state.model = load_model(model_path)
        fastapi_app.state.metrics = load_metrics(metrics_path)
        yield
        fastapi_app.state.model = None
        fastapi_app.state.metrics = {}

    application = FastAPI(
        title="India House Price Prediction API",
        version="2.0.0",
        description=(
            "Production-style MLOps FastAPI service predicting residential house prices "
            "across Indian states and cities in INR."
        ),
        lifespan=lifespan,
    )

    if static_dir.exists():
        application.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    @application.get("/", include_in_schema=False)
    def index() -> FileResponse:
        index_file = static_dir / "index.html"
        if not index_file.exists():
            raise HTTPException(status_code=404, detail="Frontend assets not found.")
        return FileResponse(index_file)

    @application.get("/health", response_model=HealthResponse)
    def health(request: Request) -> HealthResponse:
        model_loaded = getattr(request.app.state, "model", None) is not None
        status = "healthy" if model_loaded else "degraded"
        return HealthResponse(status=status, model_loaded=model_loaded)

    @application.get("/model-info", response_model=ModelInfoResponse)
    def model_info(request: Request) -> ModelInfoResponse:
        model_loaded = getattr(request.app.state, "model", None) is not None
        metrics: dict[str, float] = getattr(request.app.state, "metrics", {})
        raw_rows = metrics.get("dataset_rows")
        return ModelInfoResponse(
            model_loaded=model_loaded,
            r2_score=metrics.get("r2_score"),
            rmse=metrics.get("rmse"),
            r2_threshold=metrics.get("r2_threshold"),
            dataset_rows=int(raw_rows) if raw_rows is not None else None,
            states_count=len(STATES_AND_CITIES),
            cities_count=len(CITIES),
            currency="INR",
        )

    @application.get("/locations", response_model=LocationsResponse)
    def locations() -> LocationsResponse:
        states_payload = {
            state: [
                CityOption(
                    name=city.name,
                    tier=city.tier,
                    base_rate_sqft=city.base_rate_sqft,
                    latitude=city.latitude,
                    longitude=city.longitude,
                    has_metro=city.has_metro,
                )
                for city in cities
            ]
            for state, cities in STATES_AND_CITIES.items()
        }
        return LocationsResponse(
            states=states_payload,
            property_types=list(PROPERTY_TYPES),
            locality_zones=list(LOCALITY_ZONES),
            furnishing_options=list(FURNISHING_OPTIONS),
        )

    @application.post("/predict", response_model=PredictionResponse)
    def predict(features: HouseFeatures, request: Request) -> PredictionResponse:
        model = getattr(request.app.state, "model", None)
        if model is None:
            raise HTTPException(
                status_code=503,
                detail="Model is not loaded. Train the model using 'python -m src.train'.",
            )

        city_info = get_city_info(features.state, features.city)
        if city_info is None:  # pragma: no cover - guarded by Pydantic validator
            raise HTTPException(status_code=422, detail="Invalid state/city combination.")

        row: dict[str, object] = {
            "state": features.state,
            "city": features.city,
            "property_type": features.property_type,
            "locality_zone": features.locality_zone,
            "furnishing": features.furnishing,
            "latitude": city_info.latitude,
            "longitude": city_info.longitude,
            "area_sqft": features.area_sqft,
            "bhk": features.bhk,
            "bathrooms": features.bathrooms,
            "property_age": features.property_age,
            "floor_number": features.floor_number,
            "parking_spaces": features.parking_spaces,
            "gated_community": int(features.gated_community),
            "near_metro": int(features.near_metro),
        }
        feature_frame = pd.DataFrame([row], columns=list(FEATURE_NAMES))
        predicted_lakhs = max(1.0, float(model.predict(feature_frame)[0]))
        predicted_inr = round(predicted_lakhs * LAKH_TO_INR, 2)
        price_per_sqft = round(predicted_inr / features.area_sqft, 2)

        return PredictionResponse(
            predicted_price_inr=predicted_inr,
            predicted_price_lakhs=round(predicted_lakhs, 2),
            estimated_low_inr=round(predicted_inr * 0.94, 2),
            estimated_high_inr=round(predicted_inr * 1.06, 2),
            price_per_sqft_inr=price_per_sqft,
            city_avg_price_per_sqft=city_info.base_rate_sqft,
            market_tier=city_info.tier,
            state=features.state,
            city=features.city,
        )

    return application


app = create_app()
