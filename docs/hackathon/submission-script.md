# Submission script

## 60–90 second version

> Appeal Prepper helps San Francisco homeowners decide whether a property-tax
> assessment is worth appealing. We already had the evidence product. At this
> hackathon we used Reboot to make a paid 2026 report production-shaped.
>
> Next.js owns the customer and Stripe boundary: it creates a fixed ten-dollar
> Sandbox Checkout, verifies the raw signed webhook, and sends Reboot only a
> validated terminal payment event. Reboot is the durable system of record for
> the order, event deduplication, and report fulfillment.
>
> Here are two open views of the same opaque order. I send one simulated
> verified payment—the same Reboot API used by the Stripe webhook—and both
> views reactively converge to one versioned Appeal Prepper report without
> polling.
>
> The interesting part is failure behavior. Our tests deliver the same webhook
> twice, send two different successful events to one order, reject a
> one-cent mismatch atomically, and literally stop the Reboot server while the
> report generator is running. After restart, the order and report converge to
> the same ready artifact.
>
> We also exercised a real Stripe CLI-signed Sandbox event end to end. Stripe
> received 200 only after Reboot accepted the event, and duplicate
> authorization scheduled no second report. The fake part is narrow: today the
> generator returns a deterministic checked-in report snapshot. Replacing that
> one function with our existing exporter keeps the durable payment state
> machine intact.

## Screen sequence

1. Show the Next.js `$10` Sandbox page.
2. Open `http://localhost:5173/demo` and create a fresh demonstration order.
3. Use “Open customer report” to put the same order-specific link in two
   customer windows; both should show `Confirming payment`.
4. Return briefly to `/demo` and click “Simulate verified payment” once.
5. Show both customer windows at `Report ready` and briefly scroll the report
   snapshot.
6. Stop and restart `uv run rbt dev run`; the customer windows reconnect to
   the same ready report.
7. Show the crash test and its final `5 passed` output.
8. End on the architecture diagram or Reboot inspector.

Do not claim the demo has production authentication, paid data gating, live
Stripe charges, an admin bypass, or a real report exporter. Those are explicit
next steps, not hidden gaps.
