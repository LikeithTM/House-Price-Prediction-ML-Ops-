"""FastAPI inference service for House Price Prediction."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from src.config import FEATURE_NAMES, MODEL_PATH, PRICE_UNIT_MULTIPLIER

logger = logging.getLogger(__name__)


class HouseFeatures(BaseModel):
    """Input schema representing the 8 California Housing features."""

    MedInc: float = Field(..., gt=0, description="Median income in block group (tens of thousands USD)")
    HouseAge: float = Field(..., gt=0, le=100, description="Median house age in block group (years)")
    AveRooms: float = Field(..., gt=0, description="Average number of rooms per household")
    AveBedrms: float = Field(..., gt=0, description="Average number of bedrooms per household")
    Population: float = Field(..., gt=0, description="Block group population")
    AveOccup: float = Field(..., gt=0, description="Average number of household members")
    Latitude: float = Field(..., ge=32.0, le=42.5, description="Block group latitude (California)")
    Longitude: float = Field(..., ge=-125.0, le=-114.0, description="Block group longitude (California)")


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    model_loaded: bool


class PredictionResponse(BaseModel):
    """Prediction response schema."""

    predicted_price_usd: float


def load_model(model_path: Path = MODEL_PATH) -> Any:
    """Load the serialized model from disk if it exists, otherwise return None."""
    if not model_path.exists():
        logger.error("Model artifact not found at %s. Run 'python -m src.train' first.", model_path)
        return None
    logger.info("Loading model artifact from %s", model_path)
    return joblib.load(model_path)


def create_app(model_path: Path = MODEL_PATH) -> FastAPI:
    """Create and configure the FastAPI application instance."""

    @asynccontextmanager
    async def lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
        fastapi_app.state.model = load_model(model_path)
        yield
        fastapi_app.state.model = None

    application = FastAPI(
        title="House Price Prediction API",
        version="1.0.0",
        description="Production-style MLOps FastAPI service for California House Price Prediction.",
        lifespan=lifespan,
    )

    @application.get("/health", response_model=HealthResponse)
    def health(request: Request) -> HealthResponse:
        model_loaded = getattr(request.app.state, "model", None) is not None
        status = "healthy" if model_loaded else "degraded"
        return HealthResponse(status=status, model_loaded=model_loaded)

    @application.post("/predict", response_model=PredictionResponse)
    def predict(features: HouseFeatures, request: Request) -> PredictionResponse:
        model = getattr(request.app.state, "model", None)
        if model is None:
            raise HTTPException(
                status_code=503,
                detail="Model is not loaded. Train the model using 'python -m src.train'.",
            )

        feature_frame = pd.DataFrame(
            [[getattr(features, name) for name in FEATURE_NAMES]],
            columns=list(FEATURE_NAMES),
        )
        raw_prediction = float(model.predict(feature_frame)[0])
        predicted_price_usd = round(raw_prediction * PRICE_UNIT_MULTIPLIER, 2)
        return PredictionResponse(predicted_price_usd=predicted_price_usd)

    return application


app = create_app()
