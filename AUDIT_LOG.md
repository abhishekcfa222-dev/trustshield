# AUDIT_LOG.md

## 2026-12-25 — Phase 0 Independent Read-Only Audits
Baseline commit: `67f6a0265bb5c9e3199265bcde2019ddccead737`

### Critical Findings
- `content.py:166,187`: `_SAFE_DOMAINS` substring match allows lookalike domain bypass (`trustbank.com.evil.top`).
- `config.py:52`, `core/auth.py:24-25`, `.env.example:6`: `AUTH_MODE=none` default + untrusted `X-Demo-Role` header spoofing.
- `router.py:17-179`, `main.py:40-47`: No RBAC on analyst/admin/destructive endpoints; `/api/system/*` unauthenticated.
- `router.py:17-114`: Systemic IDOR / zero customer isolation.

### High Findings
- `content.py:181`: Leading prompt injection clears `clean` via `_INJECTION.split(text)[0]`.
- `config.py:55`: Hardcoded default `INDICATOR_HMAC_SALT`.
- `main.py:58-60`, `router.py:65`, `core/blobs.py:15-16`: Path traversal risks in SPA static serving and blob keys.
- `router.py:59-63`: Upload validates client `Content-Type` only; reads full body before checking 8 MB limit.
- `content.py:123-125`, `fusion.py:102`: Hard-hold signals suppressed below `0.5` by `confidence * LINK_FACTOR`.
- `fusion.py:12-26,99-110`: Hand-tuned/uncalibrated weights and thresholds.
- `evaluation.py:32-100`: Synthetic benchmark shares vocabulary & seeded IOCs with detector.
- `DecisionModal.tsx:20-40`: Missing `try/catch`/loading/error UI; auto-confirm in `useEffect`.
- `AnalystPage.tsx:33-43`, `IntelPage.tsx:17-25`, `InsightsPage.tsx:20-22`: Hardcoded `notes: ""`; no `.catch()` or `AbortController`.

*(Additional Medium/Low findings documented in Phase 0 report.)*

## 2026-12-25 — Phase 2 Track A Closeout & Track B Audits
- **Track A (`fix/phase2-security`, commit `bae2b13`):** PASS. All 3 minor auditor notes resolved (`payment_note` wrapped/escaped, `Image.DecompressionBombError` → 415, backslash rejected in `_is_safe_url`).
- **Track B (`fix/phase2-fraud-policy`, uncommitted):** PASS. Verified B1–B4 correctness and confirmed zero changes to fusion weights, thresholds, or signal severities.

## 2026-12-25 — Phase 4 Outstanding Verification Gaps (Honest Record)
Commit: `df612b0` on `feat/phase4-apple-ui` (local only, not pushed).
- **Real multi-instance Firestore concurrency testing:** `FirestoreStore.transactional_update()` is implemented with `@firestore.transactional`, and `MemoryStore` passed 5-thread concurrent confirm tests, but live multi-instance Firestore / Firestore Emulator contention testing has not yet been executed (GCP plugin not connected).
- **Interactive Playwright payment workflow tests:** Current `web/tests/e2e.mjs` verifies route rendering, theme toggling, HTTP 200s, and zero horizontal overflow across 16 desktop/mobile screenshots; full interactive UI click-through tests for `PASS`, `WARN` + 30s cool-off wait, `HOLD`, payment cancellation, and analyst case resolution remain to be added.
- **Remaining mobile viewport tests:** Tested at `1280×800` (desktop) and `390×844` (iPhone). Additional viewports (tablet `768×1024`, Android `412×915`, landscape) are not yet captured.
- **Phase 4 closeout independent audit:** Final diff-level audit of `store.py` / `service.py` transactional update and `styles.css` mobile rules should be included before any production release.
