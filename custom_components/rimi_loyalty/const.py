"""Constants for the Rimi Loyalty integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "rimi_loyalty"

# OAuth / OpenID Connect (discovered from the official Rimi mobile app).
# The app uses a public client (PKCE, no client secret).
OAUTH_AUTHORIZE_URL = "https://sso.onrimi.net/connect/authorize"
OAUTH_TOKEN_URL = "https://sso.onrimi.net/connect/token"
CLIENT_ID = "mobileapp"
REDIRECT_URI = "rimi://sso/app"
SCOPES = "openid profile loyalty offline_access"

# Mobile backend that serves the loyalty data.
API_BASE = "https://mobile-app.rimibaltic.com/api/v6"
CLIENT_ENDPOINT = f"{API_BASE}/client"

# Config entry keys.
CONF_REFRESH_TOKEN = "refresh_token"
CONF_LEGAL_ENTITY = "legal_entity"
CONF_ACCOUNT_TYPE = "account_type"
CONF_SCAN_INTERVAL_HOURS = "scan_interval_hours"

# Default poll cadence. The balance only moves when you shop, so a few times
# a day is plenty and keeps us gentle on Rimi's servers.
DEFAULT_SCAN_INTERVAL_HOURS = 6
MIN_SCAN_INTERVAL = timedelta(hours=1)

# A friendly label per known Baltic legal entity, for the config flow picker.
COUNTRY_BY_LEGAL_ENTITY = {
    "RIMI Latvia SIA": "Latvia",
    "Rimi Lietuva UAB": "Lithuania",
    "Rimi Eesti Food AS": "Estonia",
}

# "type 1" is the standard loyalty-cash wallet ("Mans Rimi nauda").
DEFAULT_ACCOUNT_TYPE = 1
