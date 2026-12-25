# ROADMAP.md

- **Phase 0 — Comprehensive Investigation:** *Completed* (read-only audit by 3 independent agents; baseline verified).
- **Phase 1 — Governance & Knowledge Base:** *In Progress* (8 docs on `docs/project-knowledge`, UI screenshots, detailed Phase 2 plan).
- **Phase 2 — Security Fixes vs Fraud Policy Changes:** *Pending Approval* (split into Track A: Security Fixes and Track B: Fraud Decision Policy Changes).
- **Phase 3 — RBAC, Privacy & Deployment Hardening:** Role checks, customer isolation, `privacy.py` expansion, DLP fail-closed option, `Dockerfile`/`firebase.json` hardening.
- **Phase 4 — UX Reliability, Analyst Workflow & Frontend Tests:** `DecisionModal` error/loading/idempotency, 30s cool-off timer (D-003), exact INR formatting, positive amount check, analyst notes, URL deep-linking, accessibility, shared TS types, Vitest.
- **Phase 5 — Honest Evaluation & CI/CD:** Decoupled adversarial benchmark in `evaluation.py`, GitHub Actions CI (`pytest`, `tsc`, `vite build`).
