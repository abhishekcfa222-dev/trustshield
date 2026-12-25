"""Regression tests for Phase 4 payment idempotency, terminal-state protection,
concurrent duplicate requests, and server-side 30s cool-off enforcement.
"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

os.environ.setdefault("GEMINI_BACKEND", "mock")
os.environ.setdefault("STORE_BACKEND", "memory")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.store import store  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _new_payee(client: TestClient, name: str, account: str) -> str:
    r = client.post(
        "/api/ts/beneficiaries",
        json={"customer_id": "c_priya", "display_name": name, "account": account},
    )
    assert r.status_code == 200
    return r.json()["ben_id"]


def _new_pass_payment(client: TestClient) -> dict:
    r = client.post(
        "/api/ts/assess",
        json={"customer_id": "c_priya", "ben_id": "b_kapoor", "amount": 25000},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["decision"] == "PASS"
    return body


def test_idempotent_confirm(client: TestClient):
    assessment = _new_pass_payment(client)
    pay_id = assessment["payment_id"]

    r1 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["status"] == "completed"
    assert not b1.get("idempotent")

    r2 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["status"] == "completed"
    assert b2.get("idempotent") is True


def test_idempotent_cancel(client: TestClient):
    assessment = _new_pass_payment(client)
    pay_id = assessment["payment_id"]

    r1 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "cancel"})
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["status"] == "cancelled"
    assert not b1.get("idempotent")

    r2 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "cancel"})
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["status"] == "cancelled"
    assert b2.get("idempotent") is True


def test_confirm_after_cancel_returns_409(client: TestClient):
    assessment = _new_pass_payment(client)
    pay_id = assessment["payment_id"]

    r1 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "cancel"})
    assert r1.status_code == 200

    r2 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})
    assert r2.status_code == 409


def test_cancel_after_confirm_returns_409(client: TestClient):
    assessment = _new_pass_payment(client)
    pay_id = assessment["payment_id"]

    r1 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})
    assert r1.status_code == 200

    r2 = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "cancel"})
    assert r2.status_code == 409


@pytest.mark.parametrize("terminal_status", ["released", "confirmed_scam"])
def test_confirm_terminal_state_returns_409(client: TestClient, terminal_status: str):
    assessment = _new_pass_payment(client)
    pay_id = assessment["payment_id"]
    store().update("ts_payments", pay_id, {"status": terminal_status})

    r = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})
    assert r.status_code == 409
    assert terminal_status in r.json()["detail"]


def test_concurrent_duplicate_confirms(client: TestClient):
    assessment = _new_pass_payment(client)
    pay_id = assessment["payment_id"]

    def _confirm(_: int):
        return client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})

    with ThreadPoolExecutor(max_workers=5) as executor:
        responses = list(executor.map(_confirm, range(5)))

    assert len(responses) == 5
    for resp in responses:
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"

    idempotent_flags = [bool(resp.json().get("idempotent")) for resp in responses]
    assert idempotent_flags.count(False) == 1
    assert idempotent_flags.count(True) == 4


def test_server_side_cool_off_enforcement(client: TestClient):
    ben = _new_payee(client, "Cool Off Shop", "998877665544")
    r = client.post(
        "/api/ts/assess",
        json={
            "customer_id": "c_priya",
            "ben_id": ben,
            "amount": 85000,
            "context": {"active_call": True},
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["decision"] == "WARN", f"Expected WARN assessment, got {body['decision']}"

    pay_id = body["payment_id"]
    as_id = body["assessment_id"]

    # Immediate confirm must be rejected by server-side cool-off
    blocked = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})
    assert blocked.status_code == 409
    assert "cool-off active" in blocked.json()["detail"].lower()

    # Backdate assessment created_at by 31 seconds
    old_ts = (datetime.now(timezone.utc) - timedelta(seconds=31)).isoformat()
    store().update("ts_assessments", as_id, {"created_at": old_ts})

    allowed = client.post(f"/api/ts/payments/{pay_id}/action", json={"action": "confirm"})
    assert allowed.status_code == 200
    assert allowed.json()["status"] == "completed"
