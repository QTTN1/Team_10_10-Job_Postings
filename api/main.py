"""Minimal FastAPI app: health checks only. Prediction/RAG endpoints get added later."""
from fastapi import FastAPI, HTTPException
from pathlib import Path
from pydantic import BaseModel

from typing import Optional
from jobguard_phase1_5.predict import predict_nlp
from jobguard_phase1_5.rag import predict_extended, assess_job

from database.connection import get_connection

app = FastAPI(title="JobGuard API")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/health/db")
def health_db() -> dict:
    try:
        with get_connection() as conn, conn.cursor() as cur:
            cur.execute("select 1")
            return {"status": "ok", "database": "reachable"}
    except Exception as exc:  # report, don't leak connection details
        raise HTTPException(status_code=503, detail=f"database unreachable: {type(exc).__name__}")

# location of trained models
model_dir = Path(__file__).resolve().parents[1]/"jobguard_phase1_5/output"

class JobDescription(BaseModel):
    description: str

class StructuredJob(BaseModel):
    record: dict

# nlp prediction
@app.post("/predict/nlp")
def nlp_prediction(job: JobDescription):
    if not job.description.strip():
        raise HTTPException(status_code=400,detail="description required")
    try:
        return predict_nlp(job.description,model_dir)
    except FileNotFoundError:
        raise HTTPException(status_code=503,detail="nlp model not found")

# structured prediction
@app.post("/predict/structured")
def structured_prediction(job: StructuredJob):
    try:
        return predict_extended(job.record, model_dir)
    except FileNotFoundError:
        raise HTTPException(status_code=503,detail="structured model not found")

# Shared assessment and RAG explanation
class AssessmentRequest(BaseModel):
    description: Optional[str] = None
    record: Optional[dict] = None


@app.post("/assess")
def assessment(job: AssessmentRequest):
    try:
        return assess_job(
            description=job.description,
            record=job.record,
            out=model_dir
        )
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Required model or vector index not found"
        )
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid input or incompatible artifacts"
        )