"""Phase 3 hardening tests covering Track A (RBAC & isolation), Track B (privacy/redaction), and Track C (infra)."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.config import settings
from app.core import auth, privacy
from app.main import app

REPO_ROOT = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------------------
# Track A: RBAC & Customer Isolation
# ---------------------------------------------------------------------------


def test_require_role_allows_demo_in_dev_none_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "auth_mode", "none")
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "project", None)
    monkeypatch.delenv("K_SERVICE", raising=False)

    dep = auth.require_role("analyst", "admin")
    demo_user = {"uid": "demo", "email": "demo@local", "role": "demo"}
    result = asyncio.run(dep(user=demo_user))
    assert result["role"] == "demo"


@pytest.mark.parametrize("role", ["customer", "demo"])
def test_require_role_rejects_disallowed_role_in_production(
    monkeypatch: pytest.MonkeyPatch, role: str
) -> None:
    monkeypatch.setattr(settings, "auth_mode", "none")
    monkeypatch.setattr(settings, "app_env", "production")

    dep = auth.require_role("analyst", "admin")
    user = {"uid": "u1", "email": "u1@example.com", "role": role}
    with pytest.raises(HTTPException) as exc:
        asyncio.run(dep(user=user))
    assert exc.value.status_code == 403


def test_assert_customer_access_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "auth_mode", "none")
    monkeypatch.setattr(settings, "app_env", "production")

    # Matching uid == customer_id is allowed
    auth.assert_customer_access({"uid": "cust-123", "role": "customer"}, "cust-123")

    # Analyst and admin can access any customer
    auth.assert_customer_access({"uid": "analyst-1", "role": "analyst"}, "cust-999")
    auth.assert_customer_access({"uid": "admin-1", "role": "admin"}, "cust-999")

    # Mismatched uid with non-privileged role is rejected with 403
    with pytest.raises(HTTPException) as exc:
        auth.assert_customer_access({"uid": "cust-123", "role": "customer"}, "cust-999")
    assert exc.value.status_code == 403


def test_demo_reset_rejects_non_admin_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "auth_mode", "none")
    monkeypatch.setattr(settings, "app_env", "production")

    client = TestClient(app)
    resp = client.post("/api/ts/demo/reset", headers={"X-Demo-Role": "analyst"})
    assert resp.status_code == 403

    resp_cust = client.post("/api/ts/demo/reset", headers={"X-Demo-Role": "customer"})
    assert resp_cust.status_code == 403


@pytest.mark.parametrize("path", ["/api/system/events", "/api/system/gemini-calls"])
def test_system_endpoints_reject_non_analyst_in_production(
    monkeypatch: pytest.MonkeyPatch, path: str
) -> None:
    monkeypatch.setattr(settings, "auth_mode", "none")
    monkeypatch.setattr(settings, "app_env", "production")

    client = TestClient(app)
    resp = client.get(path, headers={"X-Demo-Role": "customer"})
    assert resp.status_code == 403

    resp_demo = client.get(path, headers={"X-Demo-Role": "demo"})
    assert resp_demo.status_code == 403


def test_validate_production_rejects_typo_auth_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "auth_mode", "off")
    monkeypatch.setattr(settings, "hmac_salt", "real-non-default-secret")

    with pytest.raises(RuntimeError, match="AUTH_MODE='off'"):
        settings.validate_production()


def test_graph_campaign_rejects_non_analyst_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "auth_mode", "none")
    monkeypatch.setattr(settings, "app_env", "production")

    client = TestClient(app)
    resp = client.get("/api/ts/graph/campaign/C-17", headers={"X-Demo-Role": "customer"})
    assert resp.status_code == 403

    resp_demo = client.get("/api/ts/graph/campaign/C-17", headers={"X-Demo-Role": "demo"})
    assert resp_demo.status_code == 403


def test_get_assessment_rejects_mismatched_uid_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.store import store

    monkeypatch.setattr(settings, "auth_mode", "none")
    monkeypatch.setattr(settings, "app_env", "production")

    store().set("ts_assessments", "AS-TEST-ISO", {"assessment_id": "AS-TEST-ISO", "customer_id": "cust-owner"})
    client = TestClient(app)
    resp = client.get("/api/ts/assessments/AS-TEST-ISO", headers={"X-Demo-Role": "customer"})
    assert resp.status_code == 403


# ---------------------------------------------------------------------------
# Track B: Privacy & Redaction
# ---------------------------------------------------------------------------


def test_redact_indian_pii_and_email(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "dlp_enabled", False)

    sample = (
        "UPI: ramesh.k@okhdfcbank | IFSC: HDFC0001234 | "
        "Aadhaar1: 1234 5678 9012 | Aadhaar2: 1234-5678-9012 | "
        "Email: user.name@example.com"
    )
    redacted = privacy.redact(sample)

    assert "ramesh.k@okhdfcbank" not in redacted
    assert "[UPI]" in redacted
    assert "HDFC0001234" not in redacted
    assert "[IFSC]" in redacted
    assert "1234 5678 9012" not in redacted
    assert "1234-5678-9012" not in redacted
    assert redacted.count("[AADHAAR]") == 2
    assert "user.name@example.com" not in redacted
    assert "[EMAIL]" in redacted


def test_redact_fails_closed_when_dlp_raises_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "dlp_enabled", True)
    monkeypatch.setattr(settings, "app_env", "production")

    def _boom(_text: str) -> str:
        raise ValueError("DLP service unavailable")

    monkeypatch.setattr(privacy, "_dlp_redact", _boom)

    with pytest.raises(RuntimeError, match="DLP redaction failed"):
        privacy.redact("sensitive text ramesh.k@okhdfcbank")


# ---------------------------------------------------------------------------
# Track C: Infrastructure
# ---------------------------------------------------------------------------


def test_firebase_json_security_headers() -> None:
    firebase_path = REPO_ROOT / "firebase.json"
    data = json.loads(firebase_path.read_text(encoding="utf-8"))

    headers_map: dict[str, str] = {}
    for rule in data.get("hosting", {}).get("headers", []):
        for entry in rule.get("headers", []):
            headers_map[entry["key"]] = entry["value"]

    assert headers_map.get("X-Content-Type-Options") == "nosniff"
    assert headers_map.get("X-Frame-Options") == "DENY"


def test_dockerfile_non_root_user_and_healthcheck() -> None:
    dockerfile_text = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "USER appuser" in dockerfile_text
    assert "HEALTHCHECK" in dockerfile_text
