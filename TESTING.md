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
