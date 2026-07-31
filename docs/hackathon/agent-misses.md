# What the coding agent got wrong first

These were real implementation failures, not hypothetical test cases.

## Treating a retry signal as a domain error

The first workflow implementation caught Reboot's retry abort inside ordinary
business-error handling. That would have converted a recoverable framework
retry into an application failure. The fix was to let Reboot's retry control
flow escape unchanged and catch only the generator's domain failure.

## Modeling the dedup actor as a factory transaction

The first `PaymentEvent` design used construction semantics for event intake.
Stripe redelivery then raised `StateAlreadyConstructed` instead of returning
the stored result. The event is now addressed by the provider event ID and
uses a transactional record method, so redelivery serializes through the same
durable actor.

## Calling an unmaterialized event actor from the browser

The first external seam called a generated mutation directly on a
`PaymentEvent` actor that might not exist. The browser request could wait
indefinitely. Intake moved to the always-addressable `Checkout` service,
which delegates transactionally to the event-ID actor.

## Treating loading as an unauthorized state

Browser verification found that the payment button was disabled while the
Order reader was still loading because `undefined !== "awaiting_payment"`.
The UI now distinguishes “not loaded” from an actual unauthorized state.

## Why this matters

Each miss was at a boundary that tends to fail in production: retry semantics,
duplicate delivery, object materialization, and reactive loading. The final
tests and browser proof exercise those exact boundaries.
