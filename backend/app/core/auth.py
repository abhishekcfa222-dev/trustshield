"""Auth dependency. AUTH_MODE=none uses a demo identity (role from X-Demo-Role header);
AUTH_MODE=firebase verifies Firebase ID tokens and reads the `role` custom claim."""
from __future__ import annotations

from fastapi import Depends, Header, HTTPException

from ..config import settings

_fb_ready = False


def _init_firebase() -> None:
    global _fb_ready
    if not _fb_ready:
        import firebase_admin

        if not firebase_admin._apps:
            firebase_admin.initialize_app(options={"projectId": settings.project})
        _fb_ready = True


async def current_user(authorization: str | None = Header(default=None),
                       x_demo_role: str | None = Header(default=None)) -> dict:
    if settings.auth_mode != "firebase":
        return {"uid": "demo", "email": "demo@local", "role": x_demo_role or "demo"}
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "missing bearer token")
    _init_firebase()
    from firebase_admin import auth as fb_auth

    try:
        claims = fb_auth.verify_id_token(authorization.removeprefix("Bearer "))
    except Exception:  # noqa: BLE001
        raise HTTPException(401, "invalid token") from None
    # Without custom claims every signed-in user is a demo user with access to all views.
    return {"uid": claims["uid"], "email": claims.get("email"), "role": claims.get("role", "demo")}


def require_role(*allowed: str):
    async def _dep(user: dict = Depends(current_user)) -> dict:
        if settings.auth_mode == "none" and (not settings.is_production or settings.demo_public):
            if user.get("role") == "demo" or user.get("role") in allowed:
                return user
        if user.get("role") not in allowed:
            raise HTTPException(403, "insufficient role")
        return user

    return _dep


def assert_customer_access(user: dict, customer_id: str) -> None:
    if settings.auth_mode == "none" and (not settings.is_production or settings.demo_public):
        return
    if user.get("role") in {"analyst", "admin"} or user.get("uid") == customer_id:
        return
    raise HTTPException(403, "forbidden")
