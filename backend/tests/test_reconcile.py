from app.schemas import MedicationReconcileRequest
from app.services.reconcile import reconcile_medication_logic


def test_reconcile_prefers_recent_high_reliability_lower_metformin_with_low_egfr():
    req = MedicationReconcileRequest(
        patient_context={
            "age": 67,
            "conditions": ["Type 2 Diabetes", "Hypertension"],
            "recent_labs": {"eGFR": 45},
        },
        sources=[
            {
                "system": "Hospital EHR",
                "medication": "Metformin 1000mg twice daily",
                "last_updated": "2024-10-15",
                "source_reliability": "high",
            },
            {
                "system": "Primary Care",
                "medication": "Metformin 500mg twice daily",
                "last_updated": "2026-03-10",
                "source_reliability": "high",
            },
            {
                "system": "Pharmacy",
                "medication": "Metformin 1000mg daily",
                "last_filled": "2026-03-12",
                "source_reliability": "medium",
            },
        ],
    )

    winner, confidence, _ = reconcile_medication_logic(req)
    assert winner.medication == "Metformin 500mg twice daily"
    assert 0 <= confidence <= 1


def test_reconcile_with_single_source_returns_that_source():
    req = MedicationReconcileRequest(
        patient_context={},
        sources=[
            {
                "system": "Portal",
                "medication": "Lisinopril 10mg daily",
                "last_updated": "2026-03-12",
                "source_reliability": "medium",
            }
        ],
    )

    winner, _, _ = reconcile_medication_logic(req)
    assert winner.medication == "Lisinopril 10mg daily"