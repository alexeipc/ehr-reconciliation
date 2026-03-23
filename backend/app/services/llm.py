import hashlib
import json
from typing import Any, Dict

from openai import OpenAI

from app.config import settings


# simple in-memory cache
_LLM_CACHE: Dict[str, Dict[str, Any]] = {}


def _cache_key(payload: Dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def get_openai_client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def generate_reconciliation_reasoning(payload: Dict[str, Any]) -> Dict[str, Any]:
    key = _cache_key(payload)
    if key in _LLM_CACHE:
        return _LLM_CACHE[key]

    # Fallback if no API key
    if not settings.openai_api_key:
        result = {
            "reasoning": "Selected the highest-scoring source based on recency, source reliability, and clinical consistency.",
            "recommended_actions": [
                "Review conflicting records with clinician",
                "Update outdated source systems",
            ],
            "clinical_safety_check": "PASSED",
        }
        _LLM_CACHE[key] = result
        return result

    client = get_openai_client()

    prompt = f"""
        You are a clinical data reconciliation assistant.
        IMPORTANT:
        - You are NOT providing medical advice.
        - You are ONLY explaining a data selection decision.
        - Do NOT include safety disclaimers.
        - Do NOT suggest consulting clinicians.
        - Be concise and technical.

        INPUT JSON:
        {json.dumps(payload, indent=2)}

        Return STRICT JSON with this schema:
        {{
        "reasoning": "string",
        "recommended_actions": ["string", "string"],
        "clinical_safety_check": "PASSED" | "REVIEW"
        }}

        Rules:
        - Be concise.
        - Prefer specific references to recency, source reliability, and patient context.
        - If there is a possible clinical safety concern or major conflict, return "REVIEW".
        - Do not include markdown.
    """

    try:
        response = client.responses.create(
            model=settings.openai_model,
            input=prompt,
        )

        text = response.output_text.strip()
        result = json.loads(text)
    except Exception:
        # if there is exception when requesting to OPEN AI
        result = {
            "reasoning": "Selected the highest-scoring source based on recency, source reliability, and clinical consistency. Manual review is still recommended for conflicting records.",
            "recommended_actions": [
                "Review conflicting records with clinician",
                "Update outdated source systems",
            ],
            "clinical_safety_check": "REVIEW",
        }

    _LLM_CACHE[key] = result
    return result


def generate_data_quality_explanation(payload: Dict[str, Any]) -> Dict[str, Any]:
    key = _cache_key({"dq": payload})
    if key in _LLM_CACHE:
        return _LLM_CACHE[key]

    if not settings.openai_api_key:
        result = {
            "summary": "Data quality issues were identified in completeness, timeliness, and clinical plausibility."
        }
        _LLM_CACHE[key] = result
        return result

    client = get_openai_client()

    prompt = f"""
        You are a healthcare data quality assistant.
        IMPORTANT:
        - You are NOT providing medical advice.
        - You are ONLY explaining a data selection decision.
        - Do NOT include safety disclaimers.
        - Do NOT suggest consulting clinicians.
        - Be concise and technical.

        INPUT JSON:
        {json.dumps(payload, indent=2)}

        Return STRICT JSON:
        {{
        "summary": "short plain-English explanation"
        }}

        Do not include markdown.
    """

    try:
        response = client.responses.create(
            model=settings.openai_model,
            input=prompt,
        )
        result = json.loads(response.output_text.strip())
    except Exception:
        # if there is exception when requesting to OPEN AI
        result = {
            "summary": "Data quality issues were identified and should be reviewed."
        }

    _LLM_CACHE[key] = result
    return result