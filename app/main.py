from __future__ import annotations

import io
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.ab_tests import recommend_ab_tests
from app.competitors import get_competitor_analytics, list_segments
from app.insights import generate_insights
from app.model import DEFAULT_MODEL_PATH, MarketingSplitModel
from app.schemas import (
    AbRecommendationsResponse,
    CompetitorAnalyticsResponse,
    PredictResponse,
    SegmentInfo,
)
from app.synthetic import save_synthetic_csv
from app.users_synthetic import generate_sample_users

STATIC_DIR = Path(__file__).parent / "static"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

_model: MarketingSplitModel | None = None


def _ensure_model() -> MarketingSplitModel:
    global _model
    if _model is not None:
        return _model
    if DEFAULT_MODEL_PATH.exists():
        _model = MarketingSplitModel.load()
        return _model
    # First boot: train on synthetic data if no artifact
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = DATA_DIR / "synthetic.csv"
    if not csv_path.exists():
        save_synthetic_csv(str(csv_path))
    df = pd.read_csv(csv_path)
    _model = MarketingSplitModel().fit(df)
    _model.save()
    return _model


@asynccontextmanager
async def lifespan(app: FastAPI):
    _ensure_model()
    yield


app = FastAPI(
    title="Marketing Budget Split",
    description="Загрузите CSV с историей кампаний — получите сплит бюджета на следующий период",
    version="0.1.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/sample-csv")
async def sample_csv():
    path = DATA_DIR / "synthetic.csv"
    if not path.exists():
        save_synthetic_csv(str(path))
    return FileResponse(
        path,
        media_type="text/csv",
        filename="sample_marketing_data.csv",
    )


@app.post("/api/predict", response_model=PredictResponse)
async def predict(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Ожидается файл .csv")

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(400, "Файл слишком большой (макс. 5 МБ)")

    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(400, f"Не удалось прочитать CSV: {e}") from e

    model = _ensure_model()
    try:
        result = model.predict_split(df)
        result["insights"] = generate_insights(df)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e

    return PredictResponse(**result)


@app.get("/api/segments", response_model=list[SegmentInfo])
async def segments():
    return [SegmentInfo(**s) for s in list_segments()]


@app.get("/api/competitors/{segment_id}", response_model=CompetitorAnalyticsResponse)
async def competitors(segment_id: str):
    try:
        data = get_competitor_analytics(segment_id)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    return CompetitorAnalyticsResponse(**data)


@app.get("/api/sample-users-csv")
async def sample_users_csv():
    path = DATA_DIR / "sample_users.csv"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        generate_sample_users().to_csv(path, index=False)
    return FileResponse(
        path,
        media_type="text/csv",
        filename="sample_users.csv",
    )


@app.post("/api/ab-recommendations", response_model=AbRecommendationsResponse)
async def ab_recommendations(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(400, "Ожидается файл .csv")

    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(400, "Файл слишком большой (макс. 10 МБ)")

    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(400, f"Не удалось прочитать CSV: {e}") from e

    try:
        result = recommend_ab_tests(df)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e

    return AbRecommendationsResponse(**result)
