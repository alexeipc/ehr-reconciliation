import re
from typing import Any, Dict, List, Tuple

from app.schemas import MedicationReconcileRequest, MedicationSource
from app.services.utils import clamp, days_since


RELIABILITY_WEIGHTS = {
    "low": 0.35,
    "medium": 0.65,
    "high": 1.0,
}


def extract_metformin_daily_mg(medication: str) -> int | None:
    """
    Very simple parser just for demo logic:
    'Metformin 500mg twice daily' -> 1000
    'Metformin 1000mg daily' -> 1000
    """
    med = medication.lower()
    mg_match = re.search(r"(\d+)\s*mg", med)
    if not mg_match:
        return None

    dose = int(mg_match.group(1))

    if "twice daily" in med or "bid" in med:
        return dose * 2
    if "three times daily" in med or "tid" in med:
        return dose * 3
    return dose


def clinical_consistency_score(source: MedicationSource, patient_context: Dict[str, Any]) -> float:
    """
    Lightweight heuristic.
    Example: lower metformin total daily dose gets a boost if eGFR is reduced.
    """
    medication = source.medication.lower()
    labs = patient_context.get("recent_labs", {})
    egfr = labs.get("eGFR")

    score = 0.5

    if "metformin" in medication and isinstance(egfr, (int, float)):
        total_daily = extract_metformin_daily_mg(source.medication)
        if total_daily is not None:
            if egfr < 45 and total_daily <= 1000:
                score = 1.0
            elif egfr < 45 and total_daily > 1000:
                score = 0.3
            elif egfr < 60 and total_daily <= 1000:
                score = 0.85

    return score


def recency_score(source: MedicationSource) -> float:
    """Return a score to reflect the reliability of the data base on how old is the data

    Args:
        source (MedicationSource): the source

    Returns:
        float: the score
    """
    days = days_since(source.last_updated or source.last_filled)
    if days is None:
        return 0.4
    if days <= 7:
        return 1.0
    if days <= 30:
        return 0.85
    if days <= 90:
        return 0.65
    if days <= 180:
        return 0.45
    return 0.2


def score_source(source: MedicationSource, patient_context: Dict[str, Any]) -> float:
    """Evalulate how reliable the source

    Args:
        source (MedicationSource): the source
        patient_context (Dict[str, Any]): the patient's description

    Returns:
        float: score
    """
    reliability = RELIABILITY_WEIGHTS[source.source_reliability]
    recency = recency_score(source)
    clinical = clinical_consistency_score(source, patient_context)

    # the score is 40% reliablity score, 35% recency score, and 25% clinical score
    score = (
        0.4 * reliability +
        0.35 * recency +
        0.25 * clinical
    )
    return clamp(score, 0.0, 1.0)


def reconcile_medication_logic(req: MedicationReconcileRequest) -> Tuple[MedicationSource, float, List[Dict[str, Any]]]:
    """

    Args:
        req (MedicationReconcileRequest): the request

    Returns:
        Tuple[MedicationSource, float, List[Dict[str, Any]]]: the best score, confidence and the ranked list of scores of different sources
    """
    scored: List[Dict[str, Any]] = []

    for source in req.sources:
        score = score_source(source, req.patient_context.model_dump())
        scored.append({
            "system": source.system,
            "medication": source.medication,
            "source_reliability": source.source_reliability,
            "last_updated": source.last_updated,
            "last_filled": source.last_filled,
            "score": round(score, 4),
        })

    scored.sort(key=lambda x: x["score"], reverse=True)
    best = scored[0]

    winning_source = next(s for s in req.sources if s.system == best["system"] and s.medication == best["medication"])

    if len(scored) == 1:
        confidence = best["score"]
    else:
        # Confidence is the different between the best source and the second best source
        gap = best["score"] - scored[1]["score"]
        confidence = clamp(best["score"] * 0.75 + gap * 0.5, 0.3, 0.99)

    return winning_source, round(confidence, 2), scored