from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from app.config import settings


from app.auth import verify_api_key
from app.schemas import (
    DataQualityRequest,
    DataQualityResponse,
    MedicationReconcileRequest,
    MedicationReconcileResponse,
)
from app.services.data_quality import evaluate_data_quality
from app.services.llm import generate_data_quality_explanation, generate_reconciliation_reasoning
from app.services.reconcile import reconcile_medication_logic

from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="Clinical Data Reconciliation Engine", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # dev only
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post(
    "/api/reconcile/medication",
    response_model=MedicationReconcileResponse,
    dependencies=[Depends(verify_api_key)],
)
def reconcile_medication(req: MedicationReconcileRequest):
    # Get the winning source using heursitic
    winning_source, confidence, scored_sources = reconcile_medication_logic(req)

    # Load these answer to LMM to reason the choice
    llm_payload = {
        "patient_context": req.patient_context.model_dump(),
        "scored_sources": scored_sources,
        "selected_medication": winning_source.medication,
        "confidence_score": confidence,
    }

    llm_result = generate_reconciliation_reasoning(llm_payload)

    return MedicationReconcileResponse(
        reconciled_medication=winning_source.medication,
        confidence_score=confidence,
        reasoning=llm_result["reasoning"],
        recommended_actions=llm_result["recommended_actions"],
        clinical_safety_check=llm_result["clinical_safety_check"],
    )


@app.post(
    "/api/validate/data-quality",
    response_model=DataQualityResponse,
    dependencies=[Depends(verify_api_key)],
)
def validate_data_quality(req: DataQualityRequest):
    # Get data quality using heursitic
    overall, breakdown, issues = evaluate_data_quality(req)

    # only run LLM if enabled
    if settings.ai_data_quality:
        _ = generate_data_quality_explanation({
            "record": req.model_dump(),
            "scores": breakdown,
            "issues": [issue.model_dump() for issue in issues],
        })

    return DataQualityResponse(
        overall_score=overall,
        breakdown=breakdown,
        issues_detected=issues,
    )


@app.exception_handler(Exception)
def unhandled_exception_handler(_, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"detail": f"Internal server error: {str(exc)}"},
    )