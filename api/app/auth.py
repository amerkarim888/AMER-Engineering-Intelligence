"""Local authentication and role-based access control.

This is a deliberately small local identity layer, not Microsoft Entra ID:
API keys are stored as salted SHA-256 hashes, sent in the `X-API-Key` header,
and mapped to one of three roles. The production design in
docs/ARCHITECTURE.md replaces this with Entra ID + managed identity; the
interface (a role check on every mutating route) is the same, so the swap is
contained.
"""
from __future__ import annotations

import hashlib
import hmac
import os
from typing import Optional

from fastapi import Header, HTTPException

from .db import connect

ROLES = ("viewer", "engineer", "admin")
ROLE_RANK = {r: i for i, r in enumerate(ROLES)}
_SALT = os.environ.get("AMER_KEY_SALT", "amer-engineering-intelligence-local-salt")


def hash_key(raw: str) -> str:
    return hmac.new(_SALT.encode(), raw.encode(), hashlib.sha256).hexdigest()


def _lookup(raw: str) -> Optional[dict]:
    digest = hash_key(raw)
    with connect() as conn:
        row = conn.execute("SELECT name, role FROM users WHERE key_hash=?", (digest,)).fetchone()
        return dict(row) if row else None


def require(min_role: str = "viewer"):
    """FastAPI dependency factory: 401 when the key is unknown, 403 below `min_role`."""

    def dependency(x_api_key: Optional[str] = Header(default=None, alias="X-API-Key")) -> dict:
        if not x_api_key:
            raise HTTPException(status_code=401, detail="Missing X-API-Key header.")
        user = _lookup(x_api_key)
        if not user:
            raise HTTPException(status_code=401, detail="Unknown API key.")
        if ROLE_RANK.get(user["role"], -1) < ROLE_RANK[min_role]:
            raise HTTPException(
                status_code=403, detail=f"Role '{user['role']}' cannot perform this action (needs '{min_role}')."
            )
        return user

    return dependency
