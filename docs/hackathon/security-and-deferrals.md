# Security boundary and deliberate deferrals

## Implemented now

- Stripe Checkout uses one server-controlled product code, amount, currency,
  and active one-time Price.
- The checkout route accepts no client-controlled price or product fields.
- A Reboot order is created before Stripe Checkout with an opaque UUID and a
  non-identifying placeholder label.
- The webhook verifies Stripe's raw request signature and revalidates paid
  status, amount, currency, product code, order ID, and payment intent.
- Stripe Event ID is the durable business deduplication key. A separate stable
  UUID-shaped header handles transport idempotency.
- A paid webhook receives HTTP 2xx only after Reboot accepts the event; a
  handoff failure returns 500 so Stripe retries.
- No address, contact, owner, card, or payment-method fields cross the Stripe
  to Reboot boundary.
- The report fixture contains checked-in public property evidence and no
  customer or payment data.
- A repository scan found no committed Stripe secret or webhook secret.

## Before production

- Add method-specific service authentication between the deployed Next.js
  webhook and Reboot.
- Deploy Reboot behind an authenticated URL and configure secrets in the
  deployment provider, never the repository.
- Require purchaser authorization for order and report reads.
- Move paid 2026 report data and artifact access behind entitlement checks.
- Complete live Stripe account, payout, tax, webhook, refund, dispute, and
  delayed-payment verification.
- Replace the deterministic generator boundary with the existing report
  exporter, keyed idempotently by order ID.

## Deliberately skipped

- **Admin bypass:** useful later, but it demonstrates no new hackathon
  reliability property and should wait for real authentication.
- **Customer accounts and a general entitlement system:** unnecessary for the
  single-report invariant proved here.
- **Runtime AI agent:** report facts must remain deterministic; an agent would
  add risk without improving the payment/fulfillment proof.
- **MCP facade:** there is no clear customer or operator job that needs one
  yet.
- **Processing, failed, expired, refunds, and disputes as Reboot states:** the
  paid terminal path is complete; the broader payment lifecycle belongs in a
  later production slice.
