# TESTING.md

## Baseline Commands
- **Backend tests:**
  ```bash
  cd /home/antigravity/Sarika151999/trustshield/backend
  /home/antigravity/.venvs/trustshield/bin/python -m pytest -v
  ```
  *Latest result (2026-12-25):* `7 passed in 1.11s`.
- **Frontend build & typecheck:**
  ```bash
  cd /home/antigravity/Sarika151999/trustshield/web
  npm run build
  ```
  *Latest result (2026-12-25):* Succeeded (`tsc -b && vite build`).
- **Python dependency check:**
  ```bash
  /home/antigravity/.venvs/trustshield/bin/pip check
  ```
  *Latest result (2026-12-25):* `No broken requirements found.`

## Known Testing Gaps
- No frontend unit/component/E2E tests.
- No unit tests for `features.py`, `content.py`, `fusion.py`, `privacy.py`, `auth.py`, `blobs.py`.
- No RBAC, IDOR, upload-abuse, path-traversal, or leading-injection regression tests.
- Synthetic benchmark (`evaluation.py`) has template leakage and text-only coverage.

## Latest Verification (2026-12-25 — `fix/phase2-fraud-policy`)
- `python -m pytest -v` → **`42 passed in 1.58s`**
  - `tests/test_api.py`: 7 passed (baseline)
  - `tests/test_security_track_a.py`: 29 passed (A1–A6 + 3 auditor closeout regressions)
  - `tests/test_fraud_policy_track_b.py`: 6 passed (B1–B4 + legit/false-positive controls)
