"""HS256 JWTs issued by the BFF login and checked by every REST API."""

import time

import jwt
from fastapi import Header, HTTPException

from common.config import settings

ISSUER = "payroll-suite-bff"


def issue(subject: str, ttl_seconds: int = 3600) -> str:
    now = int(time.time())
    claims = {"sub": subject, "iss": ISSUER, "iat": now, "exp": now + ttl_seconds, "scope": "payroll:run payroll:read"}
    return jwt.encode(claims, settings().jwt_secret, algorithm="HS256")


def verify(token: str) -> dict:
    return jwt.decode(token, settings().jwt_secret, algorithms=["HS256"], issuer=ISSUER)


def require_user(authorization: str | None = Header(default=None)) -> dict:
    """FastAPI dependency: a valid `Authorization: Bearer <jwt>` or 401."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "missing bearer token", headers={"WWW-Authenticate": "Bearer"})
    try:
        return verify(authorization.split(" ", 1)[1])
    except jwt.PyJWTError as exc:
        raise HTTPException(401, f"invalid token: {exc}", headers={"WWW-Authenticate": "Bearer"}) from exc
