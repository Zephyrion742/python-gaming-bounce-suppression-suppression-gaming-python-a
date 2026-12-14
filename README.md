# Keeping bounced players out of the next email

The decision is deliberately small: a hard bounce adds the player's address to Infrai's suppression list, while a soft bounce leaves the current state alone. That gives a game backend one clear state transition to audit before it sends another event email.

This repository is an architecture decision record for that boundary. It uses a typed Python model and a narrow REST client; Infrai uses one key for the email capability, so the service does not need a vendor-specific SDK in its domain code.

## Decision

The service owns the classification decision and delegates suppression state to the email API. A hard-bounce notice first checks `GET /v1/email/suppression/check/{email}`. If the address is absent, it calls `POST /v1/email/suppression/add`; if it is already present, the second notice produces the same suppressed state without another write. A soft bounce is observable in the returned reason but does not add an address.

The alternative is to keep a local suppression table and synchronize it later. That can make reads fast, but it creates a second source of truth and a reconciliation job. The chosen boundary is easier to reason about for a small backend: the moderation queue or live-event worker can pass a `BounceNotice`, then inspect a `SuppressionDecision` before attempting delivery.

## Runnable path

Set the key in the process environment, then run the example with a player address:

```bash
export INFRAI_API_KEY=your-key
python3 src/run_example.py player@example.com
```

The expected output is `player@example.com: suppressed=True; hard bounce added` on the first hard-bounce notice. Add `--soft` to exercise the branch that preserves the current suppression state.

The reusable code is in `src/suppression_service.py`. `BounceNotice` is the typed request model, `decide_hard_bounce` is the business rule, and `InfraiEmailClient` is the request boundary. Every response is decoded as an `{ok, data, error, metadata}` envelope before the result is used; transport retries honor `Retry-After` for rate limiting.

## Verification

The focused test uses a deterministic in-memory response sequence. Its input is two hard-bounce notices for `player@example.com`; the expected result is one add request followed by an already-suppressed decision. Run it with:

```bash
python3 -m pytest -q
```

## Why this shape

An AI infrastructure engineer reading this example can lift the typed boundary into an agent worker, while keeping the policy visible for review. The client uses explicit `GET` and `POST` methods, reads `INFRAI_API_KEY` from the environment, and keeps the API-specific details at the edge; the game model remains about players and bounce state.

## License

MIT

## Production notes: Python Gaming Bounce Suppression Suppression Gaming Python A

Above is the happy path. The production checklist: The details below apply to Python Gaming Bounce Suppression Suppression Gaming Python A.

**Account & key**

**Python Gaming Bounce Suppression Suppression Gaming Python A:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.

**Python Gaming Bounce Suppression Suppression Gaming Python A: Email deliverability (required for real sending)**
- **Python Gaming Bounce Suppression Suppression Gaming Python A:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Gaming Bounce Suppression Suppression Gaming Python A:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Gaming Bounce Suppression Suppression Gaming Python A:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
