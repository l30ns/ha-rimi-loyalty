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

> **Status — personal project, power-user setup.** The data side works well, but
> getting a login token is fiddly: Rimi offers no normal API login, so you must grab a
> token yourself from the Rimi login page (see *Getting your token*). The browser
> bookmarklet only works reliably in **Firefox** (Chrome rewrites `javascript:` URLs),
> and Rimi's SSO session is short-lived, so you may need to log in fresh and retry.
> Because of that, this isn't suitable for a smooth one-click install — it's shared
> as-is for tinkerers who don't mind the manual token step.

## Sensors

| Entity | Example | Notes |
| --- | --- | --- |
| `sensor.rimi_loyalty_balance` | `9.56 EUR` | Your spendable loyalty money. Attributes: this month's earnings, expiring amount + date, reward points. |
| `sensor.rimi_loyalty_cardholder` | `John Doe` | Name on the card; card/account number as an attribute. Diagnostic. |
| `sensor.rimi_loyalty_savings` | `14.03 EUR` | Total savings/discount earned. Disabled by default. |

## Installation

### HACS (recommended)

1. HACS → **Integrations** → ⋮ → **Custom repositories** → add
   `https://github.com/l30ns/ha-rimi-loyalty`, category **Integration**.
2. **Install** Rimi Loyalty.
3. **Restart Home Assistant.**
4. **Settings → Devices & Services → Add Integration → Rimi Loyalty**, then follow
   *Getting your token* below.

<img src="docs/setup-dialog.png" alt="Rimi Loyalty setup dialog" width="440" />

### Manual

Copy `custom_components/rimi_loyalty/` into your Home Assistant `config/custom_components/`
folder and restart.

## Getting your token

Rimi offers no username/password API login, so setup uses a small **one-time browser
helper** (a bookmarklet) that performs the Rimi login in your own browser and hands back
a token. **Your password is never entered into Home Assistant.**

1. **Install the bookmarklet once.** Open [`tools/rimi-token.html`](tools/rimi-token.html)
   (download it and open locally, or view it via GitHub Pages) and **drag the
   "Rimi → HA token" button to your browser's bookmarks bar**. Can't drag? Create a
   bookmark manually and paste the code shown at the bottom of that page as its URL.
2. **Click the bookmarklet.** If you're not signed in, it opens the Rimi login — sign in,
   and you'll land on a blank page (that's expected).
3. **Click the bookmarklet again** on that page. A box pops up with your token — copy it.
4. **Paste the token** into the Home Assistant dialog and pick which country's wallet to
   track. Done.

<img src="docs/token-helper.png" alt="Token helper page" width="520" />

From then on the integration refreshes the token automatically. If it ever fully expires,
Home Assistant prompts you to run the bookmarklet again.

> The token is sensitive — it reads your loyalty-account data. Don't share or post it;
> paste it only into your own Home Assistant.

## Example dashboard card

A card with the Mans Rimi artwork and your balance — built-in
`picture-elements`, **no custom cards needed**:

```yaml
type: picture-elements
image: https://raw.githubusercontent.com/l30ns/ha-rimi-loyalty/main/assets/mans-rimi-card-bg.png
elements:
  - type: state-label
    entity: sensor.rimi_loyalty_latvia_balance
    suffix: " €"
    style:
      top: 50%
      left: 72%
      transform: translate(-50%, -50%)
      color: "#f0f0f2"
      font-size: 60px
      font-weight: "700"
```

> The decimal separator follows your Home Assistant number-format setting
> (shows `9,56 €` with a comma locale). Change the entity id if your wallet
> isn't Latvia.

Prefer something minimal? A plain entity card works too:

```yaml
type: entity
entity: sensor.rimi_loyalty_latvia_balance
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
