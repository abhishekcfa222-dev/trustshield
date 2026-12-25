"""Phase 2 Track B QA tests: hard-hold gating, velocity retries, quote grounding, and payee name mismatch."""
from __future__ import annotations

import os

os.environ.setdefault("GEMINI_BACKEND", "mock")
os.environ.setdefault("STORE_BACKEND", "memory")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.config import settings  # noqa: E402
from app.main import app  # noqa: E402
from app.trustshield.content import _post_validate, content_signals, quote_accuracy  # noqa: E402
from app.trustshield.fusion import decide, score  # noqa: E402
from app.trustshield.schemas import Entities, ScamAnalysis, Tactic  # noqa: E402


def _empty_entities() -> Entities:
    return Entities(
        urls=[],
        phone_numbers=[],
        account_numbers=[],
        upi_ids=[],
        impersonated_org=None,
        sender_id=None,
    )


def _make_analysis(
    *,
    transcript: str,
    is_scam_likely: bool,
    confidence: float,
    payment_link: str,
    tactics: list[Tactic],
    legitimate_context_confidence: float = 0.0,
) -> ScamAnalysis:
    return ScamAnalysis(
        transcript=transcript,
        is_scam_likely=is_scam_likely,
        scam_type="bank_impersonation" if is_scam_likely else "none",
        confidence=confidence,
        legitimate_context_confidence=legitimate_context_confidence,
        tactics=tactics,
        entities=_empty_entities(),
        payment_link=payment_link,
        language="en",
        summary="Test evidence summary.",
    )


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# B1: Hard-hold gating
# ---------------------------------------------------------------------------
def test_b1_safe_account_transfer_scam_unknown_link_triggers_hold():
    analysis = _make_analysis(
        transcript="Please move all your money to a safe account immediately.",
        is_scam_likely=True,
        confidence=0.70,
        payment_link="unknown",
        tactics=[
            Tactic(
                name="safe_account_transfer",
                evidence_quote="move all your money to a safe account",
                severity=0.95,
            )
        ],
    )
    signals = content_signals(analysis)
    sat = next((s for s in signals if s.code == "safe_account_transfer"), None)
    assert sat is not None
    assert sat.strength >= 0.5

    risk, _ = score(signals)
    decision, hard_rule = decide(risk, signals, vulnerable=False)
    assert decision == "HOLD"
    assert hard_rule == "safe_account_transfer"


def test_b1_safe_account_transfer_legit_control_no_hard_hold():
    analysis = _make_analysis(
        transcript="My bank advised me to keep money in a safe account.",
        is_scam_likely=False,
        confidence=0.70,
        payment_link="unknown",
        tactics=[
            Tactic(
                name="safe_account_transfer",
                evidence_quote="safe account",
                severity=0.95,
            )
        ],
    )
    signals = content_signals(analysis)
    sat = next((s for s in signals if s.code == "safe_account_transfer"), None)
    if sat is not None:
        assert sat.strength < 0.5

    risk, _ = score(signals)
    decision, hard_rule = decide(risk, signals, vulnerable=False)
    assert decision != "HOLD"
    assert hard_rule is None


# ---------------------------------------------------------------------------
# B2: Velocity retry blind spot
# ---------------------------------------------------------------------------
def test_b2_rapid_warned_and_held_attempts_count_toward_velocity_1h(client):
    ben_resp = client.post(
        "/api/ts/beneficiaries",
        json={
            "customer_id": "c_priya",
            "display_name": "Velocity Test Payee",
            "account": "998877665544",
        },
    )
    assert ben_resp.status_code == 200
    ben_id = ben_resp.json()["ben_id"]

    # First two rapid risky attempts (expected to be warned or held)
    for _ in range(2):
        r = client.post(
            "/api/ts/assess",
            json={
                "customer_id": "c_priya",
                "ben_id": ben_id,
                "amount": 85000,
                "context": {"active_call": True},
            },
        )
        assert r.status_code == 200
        assert r.json()["decision"] in ("WARN", "HOLD")

    # Third rapid attempt should now trigger velocity_1h
    r3 = client.post(
        "/api/ts/assess",
        json={
            "customer_id": "c_priya",
            "ben_id": ben_id,
            "amount": 85000,
            "context": {"active_call": True},
        },
    )
    assert r3.status_code == 200
    codes = {s["code"] for s in r3.json()["signals"]}
    assert "velocity_1h" in codes


# ---------------------------------------------------------------------------
# B3: quote_accuracy() / _post_validate() enforcement
# ---------------------------------------------------------------------------
def test_b3_post_validate_drops_hallucinated_and_keeps_grounded_tactics():
    transcript = "URGENT! Your KYC will be BLOCKED\n   today unless you verify."
    analysis = _make_analysis(
        transcript=transcript,
        is_scam_likely=True,
        confidence=0.90,
        payment_link="related",
        tactics=[
            Tactic(
                name="urgency",
                evidence_quote="your kyc will be blocked today",  # case-insensitive + whitespace-normalized
                severity=0.8,
            ),
            Tactic(
                name="remote_access_request",
                evidence_quote="please install anydesk right now",  # hallucinated, not in transcript
                severity=0.9,
            ),
        ],
    )
    validated = _post_validate(analysis)
    names = [t.name for t in validated.tactics]
    assert names == ["urgency"]
    assert quote_accuracy(validated) == 1.0


# ---------------------------------------------------------------------------
# B4: payee_name_mismatch contract
# ---------------------------------------------------------------------------
def test_b4_beneficiary_verified_name_mismatch_triggers_signal(client):
    r_ben = client.post(
        "/api/ts/beneficiaries",
        json={
            "customer_id": "c_priya",
            "display_name": "Acme Official",
            "verified_name": "Shady Shell Pvt",
            "account": "445566778899",
        },
    )
    assert r_ben.status_code == 200
    ben = r_ben.json()
    assert ben["verified_name"] == "Shady Shell Pvt"

    r_assess = client.post(
        "/api/ts/assess",
        json={
            "customer_id": "c_priya",
            "ben_id": ben["ben_id"],
            "amount": 15000,
        },
    )
    assert r_assess.status_code == 200
    codes = {s["code"] for s in r_assess.json()["signals"]}
    assert "payee_name_mismatch" in codes


def test_b4_beneficiary_omitted_verified_name_defaults_to_display_name(client):
    r_ben = client.post(
        "/api/ts/beneficiaries",
        json={
            "customer_id": "c_priya",
            "display_name": "Legit Vendor",
            "account": "445566778800",
        },
    )
    assert r_ben.status_code == 200
    ben = r_ben.json()
    assert ben["verified_name"] == "Legit Vendor"

    r_assess = client.post(
        "/api/ts/assess",
        json={
            "customer_id": "c_priya",
            "ben_id": ben["ben_id"],
            "amount": 15000,
        },
    )
    assert r_assess.status_code == 200
    codes = {s["code"] for s in r_assess.json()["signals"]}
    assert "payee_name_mismatch" not in codes


def test_b3_post_validate_drops_empty_or_whitespace_evidence_quote():
    transcript = "URGENT! Your KYC will be blocked today unless you verify."
    analysis = _make_analysis(
        transcript=transcript,
        is_scam_likely=True,
        confidence=0.90,
        payment_link="related",
        tactics=[
            Tactic(
                name="urgency",
                evidence_quote="your kyc will be blocked today",
                severity=0.8,
            ),
            Tactic(
                name="threat_or_fear",
                evidence_quote="",
                severity=0.8,
            ),
            Tactic(
                name="authority_impersonation",
                evidence_quote="   \n\t  ",
                severity=0.8,
            ),
        ],
    )
    validated = _post_validate(analysis)
    names = [t.name for t in validated.tactics]
    assert names == ["urgency"]


def test_b4_beneficiary_ignores_client_verified_name_in_production(client, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    r_ben = client.post(
        "/api/ts/beneficiaries",
        headers={"X-Demo-Role": "analyst"},
        json={
            "customer_id": "c_priya",
            "display_name": "Acme Official",
            "verified_name": "Shady Shell Pvt",
            "account": "445566778811",
        },
    )
    assert r_ben.status_code == 200
    ben = r_ben.json()
    assert ben["verified_name"] == "Acme Official"

    r_assess = client.post(
        "/api/ts/assess",
        headers={"X-Demo-Role": "analyst"},
        json={
            "customer_id": "c_priya",
            "ben_id": ben["ben_id"],
            "amount": 15000,
        },
    )
    assert r_assess.status_code == 200
    codes = {s["code"] for s in r_assess.json()["signals"]}
    assert "payee_name_mismatch" not in codes

