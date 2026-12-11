<img src="assets/valeto-logo-mark.svg" alt="Valeto" width="88" height="88">

# Valeto WhatsApp Webhook Starter

A Python reference implementation for Meta WhatsApp Cloud API signature checking, message-ID deduplication, and calendar-slot locks. The worker uses SQLite for local examples; it is not a running webhook service.

## Run the examples

```bash
python3 test_worker.py
```

Python 3.12 is used by the included container. The suite exercises HMAC acceptance and rejection, retry deduplication, competing slot claims, expired-lock auditing, and retention of confirmed slots.

```bash
docker build -t valeto-webhook-starter .
docker run --rm valeto-webhook-starter
```

The container runs the test suite and exits. It does not listen on a network port.

## What is included

- `worker.py` and `test_worker.py`: the signature helper, SQLite example, and local tests.
- `schema.sql`: illustrative PostgreSQL schema. The Python worker does not connect to it.
- `n8n-2node-intake.json`: an inactive wiring example, not a ready-to-activate workflow. It expects a separate `/ingest` service, which is not included. Do not expose it as a live Meta webhook as shipped. A live integration needs to authenticate Meta's original request before accepting or forwarding data, preserve the raw request bytes for verification, implement Meta's subscription verification, and handle durable delivery and retries.
- `docker-compose.yml` and `.env.example`: local example configuration; the PostgreSQL container is separate from the SQLite tests. Example credentials are not for deployed environments.

## Valeto

See it take a real booking first: [40-second walkthrough at SOL, Dhaka](https://youtu.be/OmDDvfitgnw).

This repo shows the three parts most WhatsApp booking bots get wrong. If you would rather have them running than build them, here is how the free starter compares with the paid kits.

| | Free starter (this repo) | Turnkey kits on [Whop](https://whop.com/valeto) |
|---|---|---|
| Price | Free, MIT | $39 Review Booster, $49 Speed-to-Lead, $99 Complete Bundle |
| What you get | Reference code and tests: signature check, message-ID dedupe, slot locks | Docker gateway plus n8n and Make blueprints |
| Live webhook service | Not included (see above) | Part of the kit gateway |
| Setup | You build and host the rest | Optional done-for-you 48h install ($399) |

- [Valeto website](https://valeto.app)
- [Valeto storefront on Whop](https://whop.com/valeto)

Use for lawful, consent-based operations. No spam, gambling, alcohol-centric venues, interest-based lending, or adult content.

Licensed under the MIT License; see [LICENSE](LICENSE).
