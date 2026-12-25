# TrustShield Free-Tier Deployment Guide (Render + Cloudflare Pages)

This guide deploys a public demo of **TrustShield** using free-tier hosting:

- **Backend (FastAPI):** Render Free Web Service (`render.yaml`)
- **Frontend (React + Vite):** Cloudflare Pages (`web/public/_redirects` for SPA routing)

---

## Important Notices Before Deploying

> **License / Distribution Notice:** The upstream repository currently has **no `LICENSE` file**. Confirm that you have permission to redistribute, fork, or deploy it publicly before pushing to a public host or sharing live demo URLs.

> **Synthetic Data & Mock Gemini Disclaimer:** The default demo configuration runs with **synthetic data**, in-memory storage (`STORE_BACKEND=memory`), and **mock Gemini** (`GEMINI_BACKEND=mock`, `GEMINI_FALLBACK_TO_MOCK=true`). It is intended for demonstration and evaluation only—do not submit real PII, live payment credentials, or production fraud reports.

> **Authentication Requirement:** Public deployments **must** use `AUTH_MODE=firebase`. Do **not** set `AUTH_MODE=none` on any publicly reachable URL.

---

## 1. Deploy the Backend on Render Free

1. Push the repository to GitHub (confirming license/distribution permission first).
2. In the [Render Dashboard](https://dashboard.render.com/), choose **New + → Blueprint** and select the repository.
3. Render reads [`render.yaml`](../render.yaml) and configures:
   - Service name: `trustshield-api` (`plan: free`)
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check path: `/api/health`
4. Review the pre-populated **secure default** environment variables:
   - `APP_ENV=production`
   - `AUTH_MODE=firebase`
   - `GEMINI_BACKEND=mock`
   - `GEMINI_FALLBACK_TO_MOCK=true`
   - `STORE_BACKEND=memory`
   - `EVENTS_BACKEND=log`
   - `BLOB_BACKEND=local`
5. Provide values for the required secrets (`sync: false` in `render.yaml`):
   - `INDICATOR_HMAC_SALT`: Generate a strong random secret (for example, `openssl rand -hex 32`).
   - `CORS_ORIGINS`: Set to your Cloudflare Pages origin(s) once created (for example, `https://trustshield-demo.pages.dev`). Separate multiple origins with commas and do not include a trailing slash.
6. Deploy and verify `https://<your-render-service>.onrender.com/api/health` returns HTTP `200`.

### Notes on Render Free Tier
- Free web services spin down after inactivity; the first request after idle may take ~30–60 seconds (cold start).
- Because `STORE_BACKEND=memory` is used in the demo, state resets on every restart or redeploy.

---

## 2. Deploy the Frontend on Cloudflare Pages

1. In the [Cloudflare Dashboard](https://dash.cloudflare.com/), go to **Workers & Pages → Create → Pages → Connect to Git** and select the repository.
2. Configure build settings:
   - **Framework preset:** Vite
   - **Root directory:** `web`
   - **Build command:** `npm ci && npm run build`
   - **Build output directory:** `dist`
3. Verify that [`web/public/_redirects`](../web/public/_redirects) is present with:
   ```text
   /* /index.html 200
   ```
   Vite copies files from `web/public/` into `web/dist/` automatically so deep links such as `/ts/analyst`, `/ts/intel`, and `/ts/insights` resolve cleanly to `index.html`.
4. Add frontend environment variables (see `web/.env.example`):
   - `VITE_FIREBASE_API_KEY`
   - `VITE_FIREBASE_AUTH_DOMAIN`
   - `VITE_FIREBASE_PROJECT_ID`
   - `VITE_FIREBASE_APP_ID`
   - If your frontend calls a separate backend origin, also configure the API base URL expected by your build environment to point to `https://<your-render-service>.onrender.com`.
5. Click **Save and Deploy**.

---

## 3. Configure `CORS_ORIGINS` and Firebase Auth

1. Copy your deployed Cloudflare Pages URL (e.g. `https://<project>.pages.dev`).
2. In **Render → `trustshield-api` → Environment**, update `CORS_ORIGINS` to that exact origin (no trailing slash) and trigger a redeploy if needed.
3. In the **Firebase Console → Authentication → Settings → Authorized domains**, add your Cloudflare Pages domain so Firebase Auth sign-in works in production.

---

## 4. Post-Deployment Verification

- Backend health check:
  ```bash
  curl -i https://<your-render-service>.onrender.com/api/health
  ```
- Confirm unauthenticated requests to protected API endpoints are rejected when `AUTH_MODE=firebase`.
- Open your Cloudflare Pages URL and verify direct navigation to `/`, `/ts/analyst`, `/ts/intel`, and `/ts/insights` loads without 404 errors.
