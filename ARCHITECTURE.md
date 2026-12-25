# ARCHITECTURE.md

## High-Level Flow
1. **Frontend (`web/`):** React 18 + TypeScript 5.6 + Vite 5.4 + Cytoscape + Recharts + Firebase client.
   - `PayPage` → `DecisionModal` (customer flow)
   - `AnalystPage` (case queue, decision replay, transcript highlights)
   - `IntelPage` + `Graph` (linked indicators, campaigns, Bank B sharing)
   - `InsightsPage` (synthetic ablation benchmark)
2. **Backend (`backend/`):** FastAPI + Pydantic v2 + NumPy + Pandas + Pillow + `google-genai`.
   - `app/main.py`: FastAPI app, lifespan data seeding, CORS, `/api/health`, `/api/system/*`, SPA static serving.
   - `app/core/`: `auth.py`, `privacy.py`, `gemini.py`, `store.py`, `blobs.py`, `events.py`, `util.py`.
   - `app/trustshield/`: `router.py`, `service.py`, `features.py`, `content.py`, `fusion.py`, `explain.py`, `intel.py`, `evaluation.py`, `data.py`, `samples.py`, `schemas.py`, `prompts/scam_analysis_v1.md`.
3. **Optional GCP Adapters (Unvalidated):** Vertex AI, Firestore, Cloud Storage, Pub/Sub, DLP, Web Risk, Firebase Auth.
