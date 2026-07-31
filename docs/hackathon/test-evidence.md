# Test evidence

Verified on July 30, 2026 from `codex/paid-report-integration`.

## Reboot

From the repository root:

```sh
uv run rbt generate
uv run mypy backend/
cd backend && uv run pytest -q
cd ../web && npm run build
```

Observed:

- API generation succeeded.
- mypy reported no issues in 14 source files.
- 5 backend tests passed.
- the Vite production build completed.

The backend tests assert:

| Scenario | Converged business result |
| --- | --- |
| Same Stripe event delivered twice | One authorized order and one ready report |
| Two successful events target one order | Second event is recorded but schedules no second fulfillment |
| Amount mismatch | Transaction aborts; order and report remain unpaid |
| Server stops during report generation | Restarted server converges to the same ready order/report artifact |
| Normal fulfillment | Ready snapshot contains the expected subject, range, three comparison records, versions, and limitations |

The crash test brings the Reboot application down only after the generator has
started, then brings the same revision back up. It waits on the reactive Report
reader and asserts that Order and Report converge to `ready` with the same
stable artifact reference.

## Next.js and Stripe adapter

From the repository root:

```sh
npm test
```

Observed:

- the Vinext production build completed;
- all 26 tests passed;
- the routes include `/api/stripe/checkout` and `/api/stripe/webhook`.

The adapter-development run also sent a real Stripe CLI-signed Sandbox event
to Reboot. The endpoint returned HTTP 200 only after Reboot accepted the
event. Inspector state showed the Stripe provenance and no second fulfillment
for an already-authorized order.

## Browser verification

- One simulated verified event moved two open browser views to `ready`.
- Both views rendered the same complete report without a custom polling loop.
- After stopping and restarting the Reboot backend, both views reconnected and
  retained the same ready report.
- The Next.js page rendered its explicit `$10` Stripe Sandbox state and could
  not be mistaken for a live checkout.
- No browser console errors were observed on the durable report view.

## Known non-blocking output

- Reboot's current WebSocket dependencies emit deprecation warnings.
- The generated Reboot web bundle and the main product bundle exceed the
  default 500 kB warning threshold.
- `npm ci` currently reports dependency advisories, including advisories in
  the Reboot React/MCP dependency chain. No forced dependency rewrite was
  applied during the hackathon.
