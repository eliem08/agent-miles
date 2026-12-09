<!-- sell-kit:start -->
# Agent Miles

[![CI](https://github.com/eliem08/agent-miles/actions/workflows/ci.yml/badge.svg)](https://github.com/eliem08/agent-miles/actions/workflows/ci.yml)

> **A loyalty program built for AI agents that shop.**

**Who it's for:** Merchants who want agent shoppers to choose them, and agent platforms optimising for users.

**The problem:** Agents compare prices instantly, so merchants need loyalty value that agents can read and factor in.

**What you get:** Point lots with expiry, tiers, fraud and velocity limits, a machine-readable offer feed and an effective-price optimiser for agents.

## Quickstart

Customers receive a release archive with the wheel and the examples. Python 3.10+ and no other dependencies.

```bash
pip install agent_miles-0.1.0-py3-none-any.whl
agent-miles program-init RunCo --rate shoes=3 --store miles.json
agent-miles reward-add "Free socks" 800 --store miles.json
agent-miles join shopper-bot --store miles.json
```

## Web app and API

Every command is also a JSON API endpoint and a browser form, served by the built-in web app.

```bash
agent-miles-web --port 8000          # then open http://127.0.0.1:8000
agent-miles-web keys create --label "first customer"   # prints an API key (stored hashed)
docker build -t agent-miles . && docker run -p 8000:8000 -e API_KEYS=sk_... -v agent-miles-data:/data agent-miles
```

Every API call needs `Authorization: Bearer <key>` once any key exists; a server on a public address refuses to start without one. Calls are rate-limited per key (60/min, `--rate`) and metered: `agent-miles-web usage` prints calls per key for billing.

Endpoints: `POST /api/demo`, `POST /api/feed`, `POST /api/program-init`, `POST /api/reward-add`, `POST /api/promo-add`, `POST /api/join`, `POST /api/purchase`, `POST /api/balance`, `POST /api/redeem`, `POST /api/pay`, `POST /api/offers`, `POST /api/billing-rate`, `POST /api/billing-customer`, `POST /api/invoice-send`, `POST /api/invoices`, plus `GET /healthz` and `GET /api/spec` (machine-readable field list).
Files are sent as `{"name": ..., "content": ...}`, folders as `{"files": [...]}` or a base64 zip.

## Deploy and sell

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/eliem08/agent-miles)

`render.yaml` (one click, above) and `fly.toml` (`fly launch --copy-config`) both run the Dockerfile with a persistent `/data` volume and a `/healthz` check.
To sell self-serve, set four variables and point a Stripe webhook at `https://<your-host>/billing/webhook` (events `checkout.session.completed` and `customer.subscription.deleted`):

| Variable | Example |
|---|---|
| `STRIPE_SECRET_KEY` | `sk_live_...` |
| `STRIPE_WEBHOOK_SECRET` | `whsec_...` |
| `STRIPE_PRICES` | `team=price_123,business=price_456` |
| `PUBLIC_URL` | `https://agent-miles.example.com` |
| `PLAN_QUOTAS` (optional) | `team=10000,business=250000` successful calls per key per month |

Buyers pick a plan on `/pricing`, pay on Stripe Checkout and see their API key once on the success page. Cancelling the subscription revokes the key. A selling server always requires a key.

## Pricing

Monthly plans start with a 14-day free trial. Prices in USD, billed monthly unless noted.

| Plan | Price | Includes |
|---|---|---|
| **Merchant** | $99 per month | Up to 10,000 members; Tiers and promos; Offer feed |
| **Growth** | $499 per month | Unlimited members; Fraud limits; Points redemption at checkout |
| **Network** | Custom (contact sales) | Dedicated support; SLA |

To start a trial or buy a plan, [request access](https://github.com/eliem08/agent-miles/issues/new?title=Agent%20Miles%20trial&labels=sales).

Plan note: every plan runs the same software, and every API key unlocks all of it. Monthly call volumes are
enforced when `PLAN_QUOTAS` is set (see Deploy and sell); seat and agent limits are licence terms the code does
not enforce. Support, SLA and done-for-you items are services.

## Licence

Proprietary. Copyright (c) 2026 eliem08. All rights reserved. Use requires a paid plan or an active trial; see [LICENSE](LICENSE).
<!-- sell-kit:end -->

## What it does

- **Earn rules**: points per $ by category, first-purchase bonus, promo
  multipliers with date windows, tier multipliers
- **Tiers** (Member / Silver / Gold / Platinum) on trailing-12-month qualifying spend,
  re-evaluated on every purchase
- **Point lots with expiry** (FIFO burn, 18-month expiry by default)
- **Redemption catalogue** (rewards with points cost and $ value) and **pay-with-points**
- **Fraud controls**: daily earn cap per member, velocity limit, self-referral block
- **Machine-readable offer feed** (`offers.json`) — exactly what an agent needs to
  compute value: earn rates, active promos, point value in $, tier thresholds
- **Agent optimiser**: given a cart and several merchants' feeds (with prices),
  pick the merchant with the lowest *effective* price (price − value of points earned)

## Quickstart

```bash
pip install -e .
agent-miles demo
agent-miles feed > offers.json
```

## Billing the merchant for points issued

```bash
agent-miles billing-rate --per-1000 2                          # $2 per 1,000 points issued, from now on
agent-miles billing-rate                                       # points issued, current fee, fees to date
agent-miles billing-customer "Acme Outdoors" --email finance@acme.example
agent-miles invoice-send                                       # Stripe invoice for fees not yet invoiced
agent-miles invoices --refresh                                 # paid or still open
```

- **What is charged:** every point awarded counts, including purchases and bonuses, even if later spent or
  expired.
- **Fee changes apply from then on:** points issued before a fee was set, or under an earlier fee, keep the
  price that applied when they were issued.
- **Invoices:** each invoice covers only fees not on an earlier one. Stripe emails it with a payment page.
  - It needs `INVOICE_STRIPE_KEY`.
  - A rerun or a retry after a timeout never bills twice.
  - The amount is recorded only once Stripe has finalised the invoice.
- **Not yet tested live:** tested with a stand-in for Stripe, not a real merchant.

## A public feed agents can find

`https://<your app>/offers.json` serves the programme's earn rates, live promotions, rewards and point value,
with no API key and open CORS, so a shopping agent can read it. The merchant links it from their own site, for
example `<link rel="alternate" type="application/json" title="loyalty offers" href=".../offers.json">`. Nothing
about members is in it.

## Roadmap

- Program federation: earn at one merchant, redeem at partners (coalition, like airline alliances)
- Signed feeds so agents can trust the published value (pairs with agentwarden)
- Agent-specific perks: API-only discounts, priority fulfilment for high-tier agents

## Development

Zero runtime dependencies; Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m unittest discover -s tests -t .           # unit + CLI smoke tests
ruff check . && ruff format --check .               # lint + format
```

```
agent_miles/core.py       domain logic (pure, importable, fully tested)
agent_miles/__main__.py   CLI (`agent-miles ...` / `python -m agent_miles ...`)
tests/                unit tests + generated CLI smoke tests
```

CI runs lint and tests on Ubuntu and Windows across Python 3.10, 3.12 and 3.13.
Design, data model, trade-offs and production path: **[ARCHITECTURE.md](ARCHITECTURE.md)**.

Part of the [agent-economy](https://github.com/eliem08/agent-economy) portfolio (idea #39).
