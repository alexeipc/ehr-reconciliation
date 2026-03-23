from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


ReliabilityLevel = Literal["low", "medium", "high"]
SeverityLevel = Literal["low", "medium", "high"]


class PatientContext(BaseModel):
    age: Optional[int] = None                                       # Age of the patient
    conditions: List[str] = Field(default_factory=list)             # List of health conditions
    recent_labs: Dict[str, Any] = Field(default_factory=dict)       # Diction array of recent lab reports


class MedicationSource(BaseModel):
    system: str                                                     # Name of the system
    medication: str                                                 # Name of the medication
    last_updated: Optional[str] = None                              # Last updated date
    last_filled: Optional[str] = None                               # Last filled date
    source_reliability: ReliabilityLevel                            # Reliabily of the source -- low, medium or high

    # Define validator for medication field
    @field_validator("medication")
    @classmethod
    def medication_not_empty(cls, v: str) -> str:
        """Make sure that the medication is not empty

        Args:
            v (str): the string for medication

        Raises:
            ValueError: Raise error if the string is empty

        Returns:
            str: the string after striping the leading and ending spaces
        """
        v = v.strip()
        if not v:
            raise ValueError("medication cannot be empty")
        return v


class MedicationReconcileRequest(BaseModel):
    patient_context: PatientContext                                 # Context of the patient
    sources: List[MedicationSource]                                 # List of prescription from different sources

    # Define validator for sources field
    @field_validator("sources")
    @classmethod
    def sources_not_empty(cls, v: List[MedicationSource]) -> List[MedicationSource]:
        """Make sure that the sources are not empty

        Args:
            v (List[MedicationSource]): the list of

        Raises:
            ValueError: raise if the length is zero

        Returns:
            List[MedicationSource]: the list of sources
        """
        if not v:
            raise ValueError("sources must not be empty")
        return v


class MedicationReconcileResponse(BaseModel):
    reconciled_medication: str                                      # The best mediation
    confidence_score: float                                         # Confidence score of the reconciliation
    reasoning: str                                                  # AI generated reasoning
    recommended_actions: List[str]                                  # Recommended actions
    clinical_safety_check: str                                      # Safety check (PASSED | REVIEW)


class Demographics(BaseModel):
    name: Optional[str] = None                                      # name
    dob: Optional[str] = None                                       # date of birth
    gender: Optional[str] = None                                    # gender F | M


class DataQualityRequest(BaseModel):
    demographics: Dict[str, Any] = Field(default_factory=dict)      # Information of that person
    medications: List[str] = Field(default_factory=list)            # List of medication
    allergies: List[str] = Field(default_factory=list)              # List of allergies
    conditions: List[str] = Field(default_factory=list)             # Medical condition of that person
    vital_signs: Dict[str, Any] = Field(default_factory=dict)       # Vital signs
    last_updated: Optional[str] = None                              # Last updated date


class DataQualityIssue(BaseModel):
    field: str                                                      # Field
    issue: str                                                      # Issue's description
    severity: SeverityLevel                                         # Serverity level -- low, medium, high


class DataQualityResponse(BaseModel):
    overall_score: int                                              # Score
    breakdown: Dict[str, int]                                       # breakdown
    issues_detected: List[DataQualityIssue]                         # List of issue with the data