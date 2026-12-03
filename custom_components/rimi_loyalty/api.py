"""Low-level OAuth + API helpers for Rimi Loyalty.

All network access goes through Home Assistant's shared aiohttp session.
These helpers are deliberately stateless: callers pass in a refresh token
and get back fresh data, so the coordinator stays the single owner of state.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
from dataclasses import dataclass
from typing import Any

from aiohttp import ClientSession

from .const import (
    API_BASE,
    CLIENT_ENDPOINT,
    CLIENT_ID,
    OAUTH_AUTHORIZE_URL,
    OAUTH_TOKEN_URL,
    REDIRECT_URI,
    SCOPES,
)


class RimiAuthError(Exception):
    """Raised when authentication fails and a new login is required."""


class RimiApiError(Exception):
    """Raised for transient API/network problems."""


@dataclass
class PkcePair:
    """A PKCE verifier/challenge pair plus the anti-forgery state."""

    verifier: str
    challenge: str
    state: str


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def generate_pkce() -> PkcePair:
    """Create a fresh PKCE pair (S256) and a random state value."""
    verifier = _b64url(secrets.token_bytes(32))
    challenge = _b64url(hashlib.sha256(verifier.encode()).digest())
    state = _b64url(secrets.token_bytes(16))
    return PkcePair(verifier=verifier, challenge=challenge, state=state)


def build_authorize_url(challenge: str, state: str) -> str:
    """Build the SSO authorize URL the user opens to log in."""
    from urllib.parse import urlencode

    params = {
        "client_id": CLIENT_ID,
        "response_type": "code",
        "scope": SCOPES,
        "redirect_uri": REDIRECT_URI,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "state": state,
    }
    return f"{OAUTH_AUTHORIZE_URL}?{urlencode(params)}"


async def exchange_code(
    session: ClientSession, code: str, verifier: str
) -> dict[str, Any]:
    """Swap an authorization code for tokens. Returns the token response."""
    data = {
        "grant_type": "authorization_code",
        "client_id": CLIENT_ID,
        "code": code,
        "code_verifier": verifier,
        "redirect_uri": REDIRECT_URI,
    }
    return await _token_request(session, data)


async def refresh_tokens(session: ClientSession, refresh_token: str) -> dict[str, Any]:
    """Use a refresh token to obtain a new access (and refresh) token."""
    data = {
        "grant_type": "refresh_token",
        "client_id": CLIENT_ID,
        "refresh_token": refresh_token,
    }
    return await _token_request(session, data)


async def _token_request(session: ClientSession, data: dict[str, str]) -> dict[str, Any]:
    try:
        async with session.post(
            OAUTH_TOKEN_URL,
            data=data,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        ) as resp:
            payload = await resp.json(content_type=None)
            if resp.status == 200 and "access_token" in payload:
                return payload
            error = (payload or {}).get("error", f"http_{resp.status}")
            # invalid_grant => the refresh/auth code is dead; user must re-login.
            if error in ("invalid_grant", "unauthorized_client", "invalid_client"):
                raise RimiAuthError(error)
            raise RimiApiError(error)
    except (RimiAuthError, RimiApiError):
        raise
    except Exception as err:  # noqa: BLE001 - network/parse failures are transient
        raise RimiApiError(str(err)) from err


async def fetch_client(session: ClientSession, access_token: str) -> dict[str, Any]:
    """Fetch the full client object (contains the accounts array)."""
    try:
        async with session.get(
            CLIENT_ENDPOINT,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            },
        ) as resp:
            if resp.status == 401:
                raise RimiAuthError("unauthorized")
            if resp.status != 200:
                raise RimiApiError(f"client endpoint returned {resp.status}")
            return await resp.json(content_type=None)
    except (RimiAuthError, RimiApiError):
        raise
    except Exception as err:  # noqa: BLE001
        raise RimiApiError(str(err)) from err


def select_account(
    client: dict[str, Any], legal_entity: str, account_type: int
) -> dict[str, Any] | None:
    """Pick the wallet matching the configured legal entity + type.

    Falls back to any account for that legal entity if the exact type is
    missing, so a program change doesn't silently break the sensor.
    """
    accounts = client.get("accounts") or []
    matches = [a for a in accounts if (a.get("legalEntity") or {}).get("name") == legal_entity]
    if not matches:
        return None
    for account in matches:
        if account.get("type") == account_type:
            return account
    return matches[0]


__all__ = [
    "API_BASE",
    "PkcePair",
    "RimiApiError",
    "RimiAuthError",
    "build_authorize_url",
    "exchange_code",
    "fetch_client",
    "generate_pkce",
    "refresh_tokens",
    "select_account",
]
