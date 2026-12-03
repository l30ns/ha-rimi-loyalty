"""Config flow for Rimi Loyalty (redirect-URL / PKCE login)."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    RimiApiError,
    RimiAuthError,
    build_authorize_url,
    exchange_code,
    fetch_client,
    generate_pkce,
)
from .const import (
    CONF_ACCOUNT_TYPE,
    CONF_LEGAL_ENTITY,
    CONF_REFRESH_TOKEN,
    CONF_SCAN_INTERVAL_HOURS,
    COUNTRY_BY_LEGAL_ENTITY,
    DEFAULT_ACCOUNT_TYPE,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
)

CONF_REDIRECT_URL = "redirect_url"


def _extract_code_and_state(pasted: str) -> tuple[str | None, str | None]:
    """Pull code+state out of a pasted redirect URL, bare query, or code."""
    pasted = pasted.strip()
    if "code=" in pasted:
        query = urlparse(pasted).query or pasted
        params = parse_qs(query)
        code = params.get("code", [None])[0]
        state = params.get("state", [None])[0]
        return code, state
    # Treat a bare string with no query markers as the code itself.
    if pasted and "=" not in pasted and "?" not in pasted:
        return pasted, None
    return None, None


class RimiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the user-driven login flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._pkce = None
        self._refresh_token: str | None = None
        self._accounts: list[dict[str, Any]] = []

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if self._pkce is None:
            self._pkce = generate_pkce()
        auth_url = build_authorize_url(self._pkce.challenge, self._pkce.state)

        if user_input is not None:
            code, state = _extract_code_and_state(user_input[CONF_REDIRECT_URL])
            if not code:
                errors["base"] = "no_code"
            elif state is not None and state != self._pkce.state:
                errors["base"] = "state_mismatch"
            else:
                session = async_get_clientsession(self.hass)
                try:
                    tokens = await exchange_code(session, code, self._pkce.verifier)
                    client = await fetch_client(session, tokens["access_token"])
                except RimiAuthError:
                    errors["base"] = "auth_failed"
                except RimiApiError:
                    errors["base"] = "cannot_connect"
                else:
                    self._refresh_token = tokens["refresh_token"]
                    self._accounts = [
                        a
                        for a in (client.get("accounts") or [])
                        if (a.get("legalEntity") or {}).get("name")
                    ]
                    return await self.async_step_account()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_REDIRECT_URL): str}),
            description_placeholders={"auth_url": auth_url},
            errors=errors,
        )

    async def async_step_account(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Let the user pick which country's wallet to track."""
        # Build one option per legal entity, labelled by country + balance.
        options: dict[str, str] = {}
        by_name: dict[str, dict[str, Any]] = {}
        for acc in self._accounts:
            name = acc["legalEntity"]["name"]
            if name in by_name and acc.get("type") != DEFAULT_ACCOUNT_TYPE:
                continue
            by_name[name] = acc
            country = COUNTRY_BY_LEGAL_ENTITY.get(name, name)
            bal = acc.get("balance", 0)
            cur = acc.get("currency", "EUR")
            options[name] = f"{country} — {bal} {cur}"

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

        # Default to the single option, or the first, when there's an obvious pick.
        default = next(iter(options))
        return self.async_show_form(
            step_id="account",
            data_schema=vol.Schema(
                {vol.Required(CONF_LEGAL_ENTITY, default=default): vol.In(options)}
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
