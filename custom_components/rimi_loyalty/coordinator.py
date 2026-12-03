"""Data update coordinator for Rimi Loyalty."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import (
    RimiApiError,
    RimiAuthError,
    fetch_client,
    refresh_tokens,
    select_account,
)
from .const import (
    CONF_ACCOUNT_TYPE,
    CONF_LEGAL_ENTITY,
    CONF_REFRESH_TOKEN,
    CONF_SCAN_INTERVAL_HOURS,
    DEFAULT_ACCOUNT_TYPE,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


class RimiCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Refreshes the access token and fetches the selected loyalty account."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        hours = entry.options.get(
            CONF_SCAN_INTERVAL_HOURS,
            entry.data.get(CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS),
        )
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(hours=max(1, int(hours))),
        )
        self.entry = entry
        self.integration_version: str | None = None
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self) -> dict[str, Any]:
        refresh_token = self.entry.data[CONF_REFRESH_TOKEN]
        legal_entity = self.entry.data[CONF_LEGAL_ENTITY]
        account_type = self.entry.data.get(CONF_ACCOUNT_TYPE, DEFAULT_ACCOUNT_TYPE)

        try:
            tokens = await refresh_tokens(self._session, refresh_token)
        except RimiAuthError as err:
            raise ConfigEntryAuthFailed(
                "Rimi login expired — please reconfigure the integration"
            ) from err
        except RimiApiError as err:
            raise UpdateFailed(f"Token refresh failed: {err}") from err

        # Refresh tokens rotate on each use — persist the new one immediately
        # so the next poll (and a restart) uses a valid token.
        new_refresh = tokens.get("refresh_token")
        if new_refresh and new_refresh != refresh_token:
            self.hass.config_entries.async_update_entry(
                self.entry,
                data={**self.entry.data, CONF_REFRESH_TOKEN: new_refresh},
            )

        try:
            client = await fetch_client(self._session, tokens["access_token"])
        except RimiAuthError as err:
            raise ConfigEntryAuthFailed("Rimi access was rejected") from err
        except RimiApiError as err:
            raise UpdateFailed(f"Fetching loyalty data failed: {err}") from err

        account = select_account(client, legal_entity, account_type)
        if account is None:
            raise UpdateFailed(
                f"No '{legal_entity}' account found in the Rimi response"
            )

        first = (client.get("firstName") or "").strip()
        last = (client.get("lastName") or "").strip()
        cardholder = " ".join(p for p in (first, last) if p) or None

        return {
            "balance": account.get("balance"),
            "month_earning": account.get("monthEarning"),
            "discount": account.get("discount"),
            "expired_balance": account.get("expiredBalance"),
            "expired_date": account.get("expiredDate"),
            "currency": account.get("currency", "EUR"),
            "reward_points": client.get("rewardPoints"),
            "legal_entity": legal_entity,
            "cardholder": cardholder,
            "card_number": client.get("cardOrAccountNumber"),
        }
