from app.schemas import MedicationReconcileRequest, DataQualityRequest
from app.services.reconcile import reconcile_medication_logic
from app.services.data_quality import evaluate_data_quality


# 1. Prefer most recent high-reliability source
def test_reconcile_prefers_recent_high_reliability():
    req = MedicationReconcileRequest(
        patient_context={},
        sources=[
            {
                "system": "Old",
                "medication": "Drug A",
                "last_updated": "2024-01-01",
                "source_reliability": "high",
            },
            {
                "system": "Recent",
                "medication": "Drug B",
                "last_updated": "2026-03-10",
                "source_reliability": "high",
            },
        ],
    )

    winner, _, _ = reconcile_medication_logic(req)
    assert winner.medication == "Drug B"


# 2. Lower dose preferred when eGFR is low (clinical logic)
def test_reconcile_egfr_prefers_lower_dose():
    req = MedicationReconcileRequest(
        patient_context={"recent_labs": {"eGFR": 40}},
        sources=[
            {
                "system": "A",
                "medication": "Metformin 1000mg twice daily",
                "last_updated": "2026-03-10",
                "source_reliability": "high",
            },
            {
                "system": "B",
                "medication": "Metformin 500mg twice daily",
                "last_updated": "2026-03-10",
                "source_reliability": "high",
            },
        ],
    )

    winner, _, _ = reconcile_medication_logic(req)
    assert "500mg" in winner.medication


# 3. Detect implausible blood pressure
def test_data_quality_detects_bad_bp():
    req = DataQualityRequest(
        demographics={},
        medications=["A"],
        allergies=[],
        conditions=[],
        vital_signs={"blood_pressure": "400/200"},
        last_updated="2026-01-01",
    )

    _, breakdown, issues = evaluate_data_quality(req)

    assert breakdown["clinical_plausibility"] < 100
    assert any("blood pressure" in i.issue.lower() for i in issues)


# 4. Missing allergies reduces completeness
def test_data_quality_missing_allergies():
    req = DataQualityRequest(
        demographics={},
        medications=["A"],
        allergies=[],
        conditions=["X"],
        vital_signs={},
        last_updated="2026-01-01",
    )

    _, breakdown, issues = evaluate_data_quality(req)

    assert breakdown["completeness"] < 100
    assert any(i.field == "allergies" for i in issues)


# 5. Old data reduces timeliness
def test_data_quality_old_data():
    req = DataQualityRequest(
        demographics={},
        medications=["A"],
        allergies=["None"],
        conditions=["X"],
        vital_signs={},
        last_updated="2020-01-01",  # very old
    )

    _, breakdown, issues = evaluate_data_quality(req)

    assert breakdown["timeliness"] < 100
    assert any("old" in i.issue.lower() for i in issues)