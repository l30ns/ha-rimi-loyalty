# Rimi Loyalty for Home Assistant

A custom [Home Assistant](https://www.home-assistant.io/) integration that shows your
**Mans Rimi nauda** loyalty balance (and savings) as sensors, using the same API the
official Rimi mobile app uses.

> Unofficial. Not affiliated with or endorsed by Rimi Baltic. Use with your own account.

## What you get

- `sensor.rimi_loyalty_balance` — your spendable loyalty money (e.g. `9.56 EUR`)
- `sensor.rimi_loyalty_savings` — total savings/discount earned (disabled by default)
- Attributes on the balance sensor: this month's earnings, expiring amount and date,
  reward points, and the account's legal entity.

The balance only changes when you shop, so the integration polls a few times a day
(default every 6 hours, configurable).

## Installation (HACS)

1. In HACS → **Integrations** → the **⋮** menu → **Custom repositories**.
2. Add `https://github.com/l30ns/ha-rimi-loyalty` as category **Integration**.
3. Install **Rimi Loyalty**, then restart Home Assistant.
4. **Settings → Devices & Services → Add Integration → Rimi Loyalty.**

## Logging in

Rimi does not offer a username/password API login, so setup uses a one-time
browser login that hands Home Assistant a token (standard OAuth with PKCE — your
password is never entered into Home Assistant).

1. The config flow shows an **Open Rimi login** link. Open it in a browser and sign in.
2. After login the browser tries to open an address starting with
   `rimi://sso/app?code=...` and shows an error or a blank page — **this is expected.**
3. Copy that full `rimi://...` address from the address bar and paste it back into
   Home Assistant.
4. Pick which country's wallet to track, and you're done.

From then on the integration refreshes its token automatically. If the token ever
fully expires, Home Assistant will ask you to log in again.

### Tip: seeing the `rimi://` address

Some browsers hide or immediately discard a failed `rimi://` redirect. If you can't
copy it:

- On **desktop Chrome/Edge**, open DevTools (F12) → **Network**, keep it recording,
  complete the login, and look for the request to `connect/authorize`; its redirect
  (`Location`) is the `rimi://sso/app?code=...` you need.
- Or paste just the **`code` value** itself into the field — the integration accepts
  the bare code too.

## How it works

- OAuth: `https://sso.onrimi.net` (public mobile client `mobileapp`, PKCE, scope
  `openid profile loyalty offline_access`).
- Data: `GET https://mobile-app.rimibaltic.com/api/v6/client` → `accounts[]`, matched
  by the account's legal entity (e.g. *RIMI Latvia SIA*).

## Example dashboard card

```yaml
type: entity
entity: sensor.rimi_loyalty_balance
name: Mans Rimi nauda
icon: mdi:cash
```

## Disclaimer

This project talks to a private API that may change or break at any time, and doing so
may be against Rimi's terms of service. It is provided as-is for personal use.
