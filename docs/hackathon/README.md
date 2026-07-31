# Appeal Prepper × Reboot hackathon proof

## What we built

Appeal Prepper helps San Francisco homeowners decide whether a property-tax
assessment is worth appealing. The existing Next.js product already knows how
to present the evidence. This project adds a production-shaped paid-report
boundary:

- Next.js creates a fixed-price Stripe Checkout Session and verifies Stripe's
  raw signed webhook.
- Reboot stores the order, deduplicates payment events, authorizes fulfillment,
  and durably produces one immutable report snapshot.
- Reboot readers push lifecycle and report changes to every open view without
  custom polling.

The hackathon generator returns a deterministic, checked-in report snapshot.
That is the one replacement seam for the existing Next.js report exporter; the
payment and fulfillment state machine is intended to remain.

## Architecture

```mermaid
flowchart LR
    U["Homeowner browser"] --> N["Next.js product"]
    N -->|"create opaque order"| C["Reboot Checkout"]
    N -->|"fixed $10 product"| S["Stripe Checkout"]
    S -->|"signed webhook"| N
    N -->|"verified event; 2xx only after acceptance"| C
    C --> E["PaymentEvent keyed by Stripe Event ID"]
    C --> O["Order"]
    O -->|"durable workflow"| G["Deterministic report boundary"]
    G --> R["Report snapshot"]
    O -->|"reactive reader"| U
    R -->|"reactive reader"| U
```

The trust boundary is intentional. Stripe secrets and raw webhook
verification stay in Next.js. Reboot receives only a server-validated terminal
payment event, records Stripe provenance, and decides whether fulfillment may
run.

## Run

From the repository root:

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

- Local demo controls: <http://localhost:5173/demo>
- Customer report: use the order-specific link created by the demo controls
- Inspector: <http://localhost:9991/__/inspect>

The `/demo` route is an explicit operator surface and is not part of the
customer UI. Its simulated verified-payment button exercises the same public
Reboot method as the signed Stripe adapter and needs no Stripe credentials.

## Judge path

1. Open `/demo` and create an order.
2. Use “Open customer report” to open the generated link in two windows.
3. Return to `/demo` and record the simulated verified payment once.
4. Watch both windows move from awaiting payment to the same ready report.
5. Stop and restart `uv run rbt dev run`.
6. Observe both windows reconnect to the same ready state.

See [test evidence](test-evidence.md), [failure lessons](agent-misses.md),
[security and deferrals](security-and-deferrals.md), and the
[submission script](submission-script.md).
