"""Config flow for Rimi Loyalty.

Login uses a one-time browser helper (bookmarklet) that performs the OAuth
dance on the Rimi SSO page and hands back a refresh token. The user pastes
that token here; from then on Home Assistant refreshes it automatically.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import RimiApiError, RimiAuthError, fetch_client, refresh_tokens
from .const import (
    CONF_ACCOUNT_TYPE,
    CONF_LEGAL_ENTITY,
    CONF_REFRESH_TOKEN,
    CONF_SCAN_INTERVAL_HOURS,
    COUNTRY_BY_LEGAL_ENTITY,
    DEFAULT_ACCOUNT_TYPE,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    HELPER_PAGE_URL,
    LOGIN_HELP_URL,
)

CONF_TOKEN_INPUT = "refresh_token"


class RimiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the token-based setup."""

    VERSION = 1

    def __init__(self) -> None:
        self._refresh_token: str | None = None
        self._accounts: list[dict[str, Any]] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            token = user_input[CONF_TOKEN_INPUT].strip()
            session = async_get_clientsession(self.hass)
            try:
                tokens = await refresh_tokens(session, token)
                client = await fetch_client(session, tokens["access_token"])
            except RimiAuthError:
                errors["base"] = "invalid_token"
            except RimiApiError:
                errors["base"] = "cannot_connect"
            else:
                # The first refresh usually rotates the token — keep the new one.
                self._refresh_token = tokens.get("refresh_token") or token
                self._accounts = [
                    a
                    for a in (client.get("accounts") or [])
                    if (a.get("legalEntity") or {}).get("name")
                ]
                return await self.async_step_account()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN_INPUT): str}),
            description_placeholders={
                "login_url": LOGIN_HELP_URL,
                "helper_url": HELPER_PAGE_URL,
            },
            errors=errors,
        )

    async def async_step_account(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick which country's wallet to track."""
        options: dict[str, str] = {}
        by_name: dict[str, dict[str, Any]] = {}
        for acc in self._accounts:
            name = acc["legalEntity"]["name"]
            if name in by_name and acc.get("type") != DEFAULT_ACCOUNT_TYPE:
                continue
            by_name[name] = acc
            country = COUNTRY_BY_LEGAL_ENTITY.get(name, name)
            options[name] = f"{country} — {acc.get('balance', 0)} {acc.get('currency', 'EUR')}"

        if not options:
            return self.async_abort(reason="no_accounts")

        if user_input is not None:
            legal_entity = user_input[CONF_LEGAL_ENTITY]
            await self.async_set_unique_id(legal_entity)
            self._abort_if_unique_id_configured()
            country = COUNTRY_BY_LEGAL_ENTITY.get(legal_entity, legal_entity)
            return self.async_create_entry(
                title=f"Rimi Loyalty ({country})",
                data={
                    CONF_REFRESH_TOKEN: self._refresh_token,
                    CONF_LEGAL_ENTITY: legal_entity,
                    CONF_ACCOUNT_TYPE: by_name[legal_entity].get(
                        "type", DEFAULT_ACCOUNT_TYPE
                    ),
                },
            )

        return self.async_show_form(
            step_id="account",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_LEGAL_ENTITY, default=next(iter(options))
                    ): vol.In(options)
                }
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(entry: ConfigEntry) -> OptionsFlow:
        return RimiOptionsFlow()


class RimiOptionsFlow(OptionsFlow):
    """Let the user tune the poll interval."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL_HOURS, default=current
                    ): vol.All(vol.Coerce(int), vol.Range(min=1, max=24))
                }
            ),
        )
