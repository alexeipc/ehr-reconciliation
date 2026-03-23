from typing import Dict, List, Tuple

from app.schemas import DataQualityIssue, DataQualityRequest
from app.services.utils import days_since


def parse_bp(bp: str) -> Tuple[int | None, int | None]:
    try:
        systolic, diastolic = bp.split("/")
        return int(systolic), int(diastolic)
    except Exception:
        return None, None


def evaluate_data_quality(req: DataQualityRequest) -> tuple[int, Dict[str, int], List[DataQualityIssue]]:
    issues: List[DataQualityIssue] = []

    # Completeness
    completeness = 100
    
    # If there is no allergy reported then reduce the completeness by 20 point
    if not req.allergies:
        completeness -= 20
        issues.append(DataQualityIssue(
            field="allergies",
            issue="No allergies documented - likely incomplete",
            severity="medium",
        ))
        
    # If there is no medication reported then reduce the completeness by 20 point
    if not req.medications:
        completeness -= 20
        issues.append(DataQualityIssue(
            field="medications",
            issue="No medications documented",
            severity="medium",
        ))
        
    # If there is no medical condition reported then reduce the completeness by 20 point
    if not req.conditions:
        completeness -= 10
        issues.append(DataQualityIssue(
            field="conditions",
            issue="No conditions documented",
            severity="low",
        ))

    # Accuracy / plausibility
    accuracy = 100
    plausibility = 100

    bp = req.vital_signs.get("blood_pressure")
    if isinstance(bp, str):
        sys, dia = parse_bp(bp)
        #check if the blook pressure is available
        if sys is None or dia is None:
            accuracy -= 25
            plausibility -= 25
            issues.append(DataQualityIssue(
                field="vital_signs.blood_pressure",
                issue="Blood pressure format invalid",
                severity="medium",
            ))
        else:
            # Check if the blood pressure is in a possible range
            if sys > 300 or dia > 180 or sys < 50 or dia < 30:
                accuracy -= 30
                plausibility -= 60
                issues.append(DataQualityIssue(
                    field="vital_signs.blood_pressure",
                    issue=f"Blood pressure {bp} is physiologically implausible",
                    severity="high",
                ))

    # Do the same thing for heart rate
    hr = req.vital_signs.get("heart_rate")
    if isinstance(hr, (int, float)) and (hr < 20 or hr > 250):
        accuracy -= 20
        plausibility -= 35
        issues.append(DataQualityIssue(
            field="vital_signs.heart_rate",
            issue=f"Heart rate {hr} is physiologically implausible",
            severity="high",
        ))

    # Timeliness
    timeliness = 100
    # Check how old the data is, if it's too old, then reduce the quality
    age_days = days_since(req.last_updated)
    if age_days is None:
        timeliness -= 25
        issues.append(DataQualityIssue(
            field="last_updated",
            issue="Missing or invalid last_updated date",
            severity="medium",
        ))
    else:
        if age_days > 210:
            timeliness -= 40
            issues.append(DataQualityIssue(
                field="last_updated",
                issue="Data is 7+ months old",
                severity="medium",
            ))
        elif age_days > 90:
            timeliness -= 20
            issues.append(DataQualityIssue(
                field="last_updated",
                issue="Data is more than 3 months old",
                severity="low",
            ))

    breakdown = {
        "completeness": max(0, completeness),
        "accuracy": max(0, accuracy),
        "timeliness": max(0, timeliness),
        "clinical_plausibility": max(0, plausibility),
    }

    # Overall is the average of all of these scores
    overall = int(round(sum(breakdown.values()) / len(breakdown)))
    
    return overall, breakdown, issues