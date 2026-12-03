<img src="brands/logo.png" alt="Rimi Loyalty" width="96" align="right" />

# Rimi Loyalty for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/v/release/l30ns/ha-rimi-loyalty?sort=semver)](https://github.com/l30ns/ha-rimi-loyalty/releases)
[![License](https://img.shields.io/github/license/l30ns/ha-rimi-loyalty.svg)](LICENSE)

Bring your [**Mans Rimi nauda**](https://www.rimi.lv/) loyalty balance into Home Assistant. This integration
signs in with your own Rimi account and exposes your loyalty money, savings and card
details as sensors — so you can show them on a dashboard, get a reminder before money
expires, or react to them in automations.

> ⚠️ **Unofficial.** Not affiliated with, endorsed by, or supported by Rimi Baltic.
> It talks to the same private API the Rimi mobile app uses, which may change or break
> at any time. Use with your own account, at your own risk.

## Sensors

| Entity | Example | Notes |
| --- | --- | --- |
| `sensor.rimi_loyalty_balance` | `9.56 EUR` | Your spendable loyalty money. Attributes: this month's earnings, expiring amount + date, reward points. |
| `sensor.rimi_loyalty_cardholder` | `John Doe` | Name on the card; card/account number as an attribute. Diagnostic. |
| `sensor.rimi_loyalty_savings` | `14.03 EUR` | Total savings/discount earned. Disabled by default. |

## Installation

### HACS (recommended)

1. HACS → **Integrations** → ⋮ → **Custom repositories**.
2. Add `https://github.com/l30ns/ha-rimi-loyalty` with category **Integration**.
3. Install **Rimi Loyalty**, then **restart Home Assistant**.
4. **Settings → Devices & Services → Add Integration → Rimi Loyalty.**

### Manual

Copy `custom_components/rimi_loyalty/` into your Home Assistant `config/custom_components/`
folder and restart.

## Logging in

Rimi has no username/password API login, so setup uses a one-time browser login that
hands Home Assistant a token. **Your password is never entered into Home Assistant** —
this is standard OAuth with PKCE.

1. The config flow shows an **Open Rimi login** link. Open it in a browser and sign in.
2. After login, the browser tries to open an address starting with
   `rimi://sso/app?code=...` and shows an error or blank page — **this is expected.**
3. Copy that full `rimi://...` address from the address bar and paste it back into
   Home Assistant. (You can also paste just the `code` value.)
4. Choose which country's wallet to track, and you're done.

From then on the integration refreshes its token automatically. If it ever fully
expires, Home Assistant prompts you to log in again.

<details>
<summary>Can't see the <code>rimi://</code> address?</summary>

Some browsers discard the failed `rimi://` redirect instantly. If so, open DevTools
(F12) → **Network** before logging in, complete the login, and read the `Location` of
the request to `connect/authorize` — that's your `rimi://sso/app?code=...`.
</details>

## Example dashboard card

```yaml
type: entity
entity: sensor.rimi_loyalty_balance
name: Mans Rimi nauda
icon: mdi:cash
```

### Idea: warn before money expires

```yaml
alias: Rimi money expiring soon
trigger:
  - platform: template
    value_template: >
      {{ (as_timestamp(state_attr('sensor.rimi_loyalty_balance','expiring_date'))
          - as_timestamp(now())) < 7*24*3600 }}
action:
  - service: notify.notify
    data:
      message: >
        Your Rimi balance is expiring soon:
        {{ state_attr('sensor.rimi_loyalty_balance','expiring_balance') }} EUR.
```

## How it works

- **Auth:** `https://sso.onrimi.net` — public mobile client `mobileapp`, PKCE,
  scope `openid profile loyalty offline_access`.
- **Data:** `GET https://mobile-app.rimibaltic.com/api/v6/client` → `accounts[]`,
  matched by legal entity (e.g. *RIMI Latvia SIA*). Polls every few hours (configurable).

## Roadmap

- Icon/logo in `home-assistant/brands`
- Optional sensors: reward points, this-month earnings, expiring-balance binary sensor
- Loyalty-card barcode for tablet dashboards
- Personal offers / coupons count

## License

[MIT](LICENSE)
