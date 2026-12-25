from __future__ import annotations

import logging
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .config import settings
from .core.auth import require_role
from .core.events import bus
from .core.gemini import call_log

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

_RATE_LIMIT = 120
_RATE_WINDOW = 60.0
_hits: dict[str, list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validate_production()
    from .trustshield import data as ts_data

    ts_data.seed()
    yield


app = FastAPI(title="TrustShield - Pre-payment Scam Protection", version="0.1.0", lifespan=lifespan)
cors_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    if request.url.path.startswith("/api/") and request.url.path != "/api/health":
        client_ip = (request.headers.get("x-forwarded-for", "").split(",")[0].strip()
                     or (request.client.host if request.client else "unknown"))
        now = time.monotonic()
        bucket = [t for t in _hits[client_ip] if now - t < _RATE_WINDOW]
        if len(bucket) >= _RATE_LIMIT:
            return JSONResponse(
                status_code=429,
                content={"detail": "rate limit exceeded; please retry shortly"},
                headers={"Retry-After": "60"},
            )
        bucket.append(now)
        _hits[client_ip] = bucket
    return await call_next(request)

from .trustshield.router import router as ts_router  # noqa: E402

app.include_router(ts_router)


@app.get("/api/health")
def health():
    return {"ok": True, "config": settings.public()}


@app.get("/api/system/gemini-calls")
def gemini_calls(n: int = 30, user=Depends(require_role("analyst", "admin"))):
    return call_log.recent(n)


@app.get("/api/system/events")
def events(n: int = 40, prefix: str | None = None, user=Depends(require_role("analyst", "admin"))):
    return bus().recent(n, prefix)


# ---- serve the built React app (single-container deploy) ----
if settings.static_dir.exists():
    app.mount("/assets", StaticFiles(directory=settings.static_dir / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        root = settings.static_dir.resolve()
        f = (root / path).resolve()
        if not f.is_relative_to(root):
            raise HTTPException(status_code=404, detail="Not Found")
        if path and f.is_file():
            return FileResponse(f)
        return FileResponse(root / "index.html")
