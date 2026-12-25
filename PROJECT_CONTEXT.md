# PROJECT_CONTEXT.md

## Overview
- **Product:** TrustShield — pre-payment Authorized Push Payment (APP) scam intervention prototype.
- **Core Idea:** Evaluate *what may be influencing the customer* alongside transaction behaviour using a neuro-symbolic split (Gemini parses multimodal evidence; deterministic policy owns `PASS / WARN / HOLD`).
- **Upstream Repository:** `https://github.com/Sarika151999/trustshield` (kept untouched).
- **Working Fork:** `https://github.com/abhishekcfa222-dev/trustshield` (`origin`).
- **Baseline Commit:** `67f6a0265bb5c9e3199265bcde2019ddccead737` (`final submission`).
- **License:** **Missing** upstream `LICENSE` file. Do not redistribute/publish outside approved fork governance.

## Environment (Verified)
- Cloud Linux VM (Ubuntu 24.04), persistent per conversation.
- Python venv: `/home/antigravity/.venvs/trustshield` (Python 3.12.16).
- Node.js `v22.23.5`, npm `12.2.2`, Docker `29.10.0`.
- Baseline backend tests: `python -m pytest -v` → `7 passed in 1.11s`.
- Baseline frontend build: `npm run build` → succeeded (`dist/assets/index-D3mUtBKq.js` 1,024.74 kB).
- GCP plugins: Not connected (`google-cloud-agy-remote-beta` unavailable); offline mode only.
