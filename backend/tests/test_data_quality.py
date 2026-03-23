from app.schemas import DataQualityRequest
from app.services.data_quality import evaluate_data_quality


def test_detects_implausible_bp():
    req = DataQualityRequest(
        demographics={"name": "John Doe", "dob": "1955-03-15", "gender": "M"},
        medications=["Metformin 500mg", "Lisinopril 10mg"],
        allergies=[],
        conditions=["Type 2 Diabetes"],
        vital_signs={"blood_pressure": "340/180", "heart_rate": 72},
        last_updated="2024-06-15",
    )

    overall, breakdown, issues = evaluate_data_quality(req)
    assert overall < 100
    assert breakdown["clinical_plausibility"] < 100
    assert any("implausible" in issue.issue.lower() for issue in issues)


def test_missing_allergies_reduces_completeness():
    req = DataQualityRequest(
        demographics={"name": "John Doe"},
        medications=["Metformin 500mg"],
        allergies=[],
        conditions=["Type 2 Diabetes"],
        vital_signs={},
        last_updated="2026-03-01",
    )

    _, breakdown, issues = evaluate_data_quality(req)
    assert breakdown["completeness"] < 100
    assert any(issue.field == "allergies" for issue in issues)