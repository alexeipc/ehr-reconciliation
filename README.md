# Clinical Data Reconciliation & Quality Validation System

## Overview
This project implements a full-stack system for:
- **Medication reconciliation** across conflicting sources  
- **Clinical data quality validation** using heuristic scoring  

It combines deterministic logic with optional LLM-based explanations.

---

# How to Run Locally

## 1. Backend Setup

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create `.env`:

```env
OPENAI_API_KEY=your_key_here
APP_API_KEY=supersecret123
AI_DATA_QUALITY=false
```

Run server:

```bash
uvicorn app.main:app --reload
```

Backend runs at:
```
http://127.0.0.1:8000
```

---

## 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at:
```
http://localhost:5173
```

---

# LLM API Used

- **Provider:** OpenAI  
- **Model:** `gpt-4.1-mini`

### Why this choice:
- Fast and cost-efficient  
- Strong structured reasoning capability  
- Good balance between latency and output quality  

### Usage:
- Only used for **data quality explanation** because over-use can cost a lot of token and increase waiting time.
- Controlled via feature flag:

```env
AI_DATA_QUALITY=true
```

### Important:
LLM output is **non-critical** and does not affect scoring logic.

---

# Architecture Decisions

## 1. Separation of Deterministic Logic and AI
- Core logic (reconciliation + scoring) is fully deterministic  
- AI is only used for explanation  
- Ensures:
  - reproducibility  
  - testability  
  - safety  

---

## 2. Feature Flag for AI
```python
if settings.ai_data_quality:
```

- Avoids unnecessary API calls  
- Enables offline testing  
- Prevents cost issues  

---

## 3. Heuristic-Based Scoring System

### Data Quality Dimensions:
- completeness  
- plausibility  
- timeliness  

### Why:
- Transparent and explainable  
- Easy to test  
- Domain-aligned with healthcare data validation  

---

## 4. Reconciliation Strategy

Prioritization:
1. Source reliability  
2. Recency (last updated / filled)  
3. Clinical safety (e.g., eGFR adjustments)  

---

## 5. Type-Safe Frontend (TypeScript)
- Mirrors backend schema  
- Reduces runtime errors  
- Improves maintainability  

---

## 6. CORS Handling
- Required due to frontend/backend separation  
- Enabled via FastAPI middleware  

---

# Trade-offs

| Decision | Trade-off |
|--------|---------|
| Heuristics over ML | Simpler but less adaptive |
| AI optional | Safer but less powerful |
| Single-page frontend | Faster dev, less scalable |
| No database | Stateless but no persistence |

---

# Testing

Run:

```bash
python -m pytest tests -v
```

Coverage includes:
- reconciliation logic  
- clinical heuristics (e.g., eGFR)  
- data quality scoring  
- edge cases (missing fields, implausible values)  

---

# Example Test Data

### Reconciliation Input
```json
{
  "patient_context": { "recent_labs": { "eGFR": 45 } },
  "sources": [
    {"medication": "Metformin 1000mg", "source_reliability": "high"},
    {"medication": "Metformin 500mg", "source_reliability": "high"}
  ]
}
```

---

### Data Quality Input
```json
{
  "vital_signs": { "blood_pressure": "340/180" },
  "last_updated": "2020-01-01"
}
```

---

# What I Would Improve With More Time

- Add database (PostgreSQL) for persistence  
- Store audit logs of decisions  
- Replace JSON input with structured UI forms  
- Add authentication (JWT)  
- Improve clinical rule coverage  
- Add real EHR/FHIR integration  
- Expand test coverage (API + integration tests)  

---

# Time Spent

| Component | Time |
|----------|------|
| Backend logic | ~4-5 hours |
| LLM integration | ~1 hours |
| Testing | ~1.5 hours |
| Frontend | ~0.5 hours (with the help of AI) |
| Debugging / setup | ~0.5 hours |

---

# Repository Contents

- Full backend (FastAPI)  
- Frontend (React + TypeScript + Tailwind)  
- Test suite  
- Example inputs  
- README + architecture documentation  

---
