# Appeal Prepper × Reboot paid-report proof

This standalone hackathon repository is the Reboot system of record for a
future paid 2026 Appeal Prepper report. It complements the existing Next.js
product and its Stripe Sandbox adapter, which are intentionally outside this
public repository.

The hackathon version uses a deterministic report snapshot built from
checked-in Appeal Prepper evidence. Its durable order, payment-event, and
report semantics are intended to remain when the fixture boundary is replaced
with the existing report export path.

## Prerequisite: a running Docker daemon

Reboot runs a local Envoy proxy in development, so the Docker CLI must be able
to reach a running Docker-compatible daemon. On macOS with Colima:

```sh
colima start
docker info
```

Docker Desktop is also supported. If Reboot reports that it cannot connect to
`/var/run/docker.sock`, the daemon is not running; the application code has
not started yet.

## Run it

This project is pinned to Python 3.11 because Reboot 1.4.0's gRPC dependency
does not provide a working Python 3.13 build in this environment.

```sh
uv sync
cd web && npm install && cd ..
uv run rbt dev run
```

In a second terminal:

```sh
cd web
npm run dev
```

Open:

- Local demo controls: http://localhost:5173/demo
- Customer report: use the order-specific link created by the demo controls
- Reboot state inspector: http://localhost:9991/__/inspect

The missing `.env` warning is expected: this demo has no secrets. The `/demo`
route is deliberately separate from the customer report surface. The
production Stripe webhook remains in the Next.js app and calls Reboot only
after Stripe signature verification.

## API surface

- `Checkout.create_order`: atomically creates the order and report actors.
- `Checkout.record_verified_payment`: provider-neutral intake for an
  already-verified Stripe event.
- `Order.get`: live order status and authorization details.
- `Report.get`: live fulfillment and artifact status.
- `Order.fulfill`: durable workflow that generates and commits the report.
- `PaymentEvent.get`: diagnostic view of a deduplicated provider event.

`PaymentEvent.record`, report mutations, and fulfillment transitions are
implementation methods used inside transactions/workflows. Production
authorization must make them app-internal.

## Reboot primitives used

| Primitive | Where it appears | What it protects |
| --- | --- | --- |
| State models and servicers | [`api/appeal_prepper/v1/paid_reports.py`](api/appeal_prepper/v1/paid_reports.py) and [`backend/src/paid_reports_servicers.py`](backend/src/paid_reports_servicers.py) | Durable order, payment-event, and report state |
| Readers | `Order.get`, `Report.get`, and `PaymentEvent.get` | Reactive customer and inspector views without custom polling |
| Writers | `Checkout.create_order` and `Checkout.record_verified_payment` | Typed order creation and provider-neutral verified-payment intake |
| Transactions | Payment-event recording and authorization | Atomic rejection of mismatched payments and consistent multi-object updates |
| Durable workflow | `Order.fulfill` | Restart-safe report generation and exactly-one committed artifact |
| Failure injection tests | [`backend/tests/paid_reports_test.py`](backend/tests/paid_reports_test.py) | Duplicate delivery, competing events, rollback, and server loss during generation |
| Reboot web bindings | [`web/src/App.tsx`](web/src/App.tsx) | Live customer state plus a separate local operator surface |

## Verify it

```sh
uv run rbt generate
uv run mypy backend/
cd backend && uv run pytest
cd ../web && npm run build
```

The five backend stories cover:

1. duplicate delivery of the same payment event;
2. two successful payment events for one order;
3. the complete, versioned product snapshot;
4. amount/currency mismatch with full rollback; and
5. a server crash inside report generation followed by convergence to one
   ready order/report artifact.

## Stripe boundary

The Next.js application owns Checkout Session creation, sandbox Product and
Price configuration, webhook signature verification, and the customer-facing
payment UI.

After verification, that webhook should call:

```text
Checkout.record_verified_payment(
  provider_event_id = Stripe Event.id,
  provider = "stripe_sandbox" or "stripe",
  order_id = Checkout Session metadata.order_id,
  amount_cents = Checkout Session amount_total,
  currency = Checkout Session currency,
  event_type = Stripe Event.type,
  event_created_at = Stripe Event.created,
  livemode = Stripe Event.livemode,
  product_code = server-validated report product code,
  checkout_session_id = Checkout Session.id,
  payment_intent_id = Checkout Session.payment_intent,
  payment_status = Checkout Session.payment_status,
)
```

Reboot owns deduplication, authorization state, and fulfillment after that
boundary. No Stripe secret crosses into this application.

Recording processing, failed, and expired Session states is the next Stripe
adapter method. It is intentionally separate from
`record_verified_payment`, which authorizes fulfillment only after the Stripe
route has accepted a paid terminal event.

## Demo narration

> The existing site can show a report, and the Stripe work can take a
> sandbox payment. This Reboot service makes the handoff production-shaped:
> a verified event authorizes one order and schedules one durable fulfillment
> workflow. We test duplicate webhooks, invalid amounts, competing successful
> events, and an actual server crash during generation. In every case the
> order and report converge to one consistent result.

The hackathon architecture, test evidence, failure story, security boundaries,
and demo script are in [`docs/hackathon/`](docs/hackathon/README.md).
