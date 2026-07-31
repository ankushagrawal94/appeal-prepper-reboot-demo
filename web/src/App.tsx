import { FormEvent, useState } from "react";
import {
  useCheckout,
  useOrder,
  useReport,
} from "./api/appeal_prepper/v1/paid_reports_rbt_react";


const CHECKOUT_ID = "appeal-prepper-paid-report-checkout";
const REPORT_PRICE_CENTS = 1000;
const APPEAL_PREPPER_URL = "https://ankushagrawal.com/appeal-prep/";

function orderIdFromUrl(): string | null {
  return new URLSearchParams(window.location.search).get("orderId")?.trim() || null;
}

function customerReportUrl(orderId: string): string {
  const url = new URL("/", window.location.origin);
  url.searchParams.set("orderId", orderId);
  return url.toString();
}

function friendlyError(aborted: {
  error: { type: string } & Record<string, unknown>;
  message: string;
}): string {
  switch (aborted.error.type) {
    case "PaymentMismatchError":
      return "The verified payment did not match this order.";
    case "UnknownOrderError":
      return "The payment refers to an order that does not exist.";
    case "InvalidOrderError":
      return String(aborted.error.reason ?? "The order is invalid.");
    case "PaymentEventConflictError":
      return "That payment event ID was already used for another payload.";
    default:
      return aborted.message || "The request could not be completed.";
  }
}

function SiteHeader() {
  return (
    <header className="site-header">
      <a className="brand" href={APPEAL_PREPPER_URL}>
        Appeal Prepper
      </a>
      <a className="site-header__link" href={APPEAL_PREPPER_URL}>
        Back to Appeal Prepper
      </a>
    </header>
  );
}

function ReportUnavailable() {
  return (
    <main className="customer-page">
      <SiteHeader />
      <section className="access-card">
        <p className="eyebrow">2026 property report</p>
        <h1>Open your personal report link.</h1>
        <p>
          This page needs your order-specific report link. Use that link to
          check preparation status and return to your report.
        </p>
        <a className="button button--primary" href={APPEAL_PREPPER_URL}>
          Return to Appeal Prepper
        </a>
        <p className="access-card__help">
          Keep your report link somewhere safe so you can return while the
          report is being prepared.
        </p>
      </section>
    </main>
  );
}

function CustomerReport({ orderId }: { orderId: string }) {
  const order = useOrder({ id: orderId });
  const report = useReport({ id: orderId });
  const orderState = order.useGet().response;
  const reportState = report.useGet().response;
  const isReady = reportState?.status === "ready";

  const status =
    orderState?.status === "ready"
      ? "Report ready"
      : orderState?.status === "generating_report" ||
          orderState?.status === "payment_authorized"
        ? "Preparing report"
        : orderState?.status === "awaiting_payment"
          ? "Confirming payment"
          : "Checking order";

  return (
    <main className="customer-page">
      <SiteHeader />
      <div className="report-page">
        <section className="report-heading" aria-live="polite">
          <div>
            <p className="eyebrow">Your 2026 property report</p>
            <h1>
              {isReady
                ? reportState.subjectLabel
                : "We’re preparing your report."}
            </h1>
            <p className="report-heading__lede">
              {isReady
                ? "A time-stamped view of the public evidence available for your assessment review."
                : "This page will update when payment is confirmed and your evidence is ready."}
            </p>
          </div>
          <span className={`customer-status customer-status--${reportState?.status ?? "loading"}`}>
            {status}
          </span>
        </section>

        <dl className="order-summary">
          <div>
            <dt>Report year</dt>
            <dd>2026</dd>
          </div>
          <div>
            <dt>Order total</dt>
            <dd>$10.00 USD</dd>
          </div>
          <div>
            <dt>Order reference</dt>
            <dd className="mono">{orderId.slice(0, 18)}…</dd>
          </div>
        </dl>

        {isReady ? (
          <article className="report-document">
            <header className="report-document__header">
              <div>
                <p className="eyebrow">Assessment evidence report</p>
                <h2>{reportState.subjectLabel}</h2>
                <p>Assessor parcel number {reportState.subjectApn}</p>
              </div>
              <span className="report-document__year">2026</span>
            </header>

            <section className="report-signal">
              <span>Screening conclusion</span>
              <strong>{reportState.appealSignal}</strong>
            </section>

            <dl className="report-metrics">
              <div>
                <dt>Assessment used</dt>
                <dd>{reportState.assessmentSummary}</dd>
              </div>
              <div>
                <dt>Supported comparison range</dt>
                <dd>{reportState.supportedRange}</dd>
              </div>
              <div>
                <dt>Evidence included through</dt>
                <dd>{reportState.evidenceCutoff}</dd>
              </div>
            </dl>

            <section className="report-section">
              <div className="report-section__heading">
                <div>
                  <p className="eyebrow">Properties reviewed</p>
                  <h3>Comparison evidence</h3>
                </div>
                <span>Strongest three shown</span>
              </div>
              <div className="comparable-list">
                {reportState.comparables.map((comparable) => (
                  <article
                    className="comparable"
                    key={`${comparable.address}-${comparable.eventDate}`}
                  >
                    <div>
                      <strong>{comparable.address}</strong>
                      <span>{comparable.eventDate}</span>
                    </div>
                    <div>
                      <strong>{comparable.value}</strong>
                      <span>{comparable.recordedFacts}</span>
                    </div>
                    <small>{comparable.source}</small>
                  </article>
                ))}
              </div>
            </section>

            <div className="report-columns">
              <section>
                <h3>Verify before relying</h3>
                <ul>
                  {reportState.evidenceChecklist.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </section>
              <section>
                <h3>Recommended next steps</h3>
                <ul>
                  {reportState.nextSteps.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </section>
            </div>

            <details className="report-details">
              <summary>Report details and limitations</summary>
              <p>{reportState.summary}</p>
              <p>
                Evidence version: <span className="mono">{reportState.dataVersion}</span>
              </p>
              <ul>
                {reportState.limitations.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </details>
          </article>
        ) : (
          <section className="preparing-card" aria-live="polite">
            <div className="preparing-card__mark" aria-hidden="true">
              AP
            </div>
            <div>
              <h2>{status}</h2>
              <p>
                Keep this page open. You can also return using this same
                order-specific link.
              </p>
              <ol>
                <li className={orderState ? "complete" : ""}>
                  Order received
                </li>
                <li
                  className={
                    orderState?.status !== "awaiting_payment" && orderState
                      ? "complete"
                      : ""
                  }
                >
                  Payment confirmed
                </li>
                <li className={isReady ? "complete" : ""}>Report prepared</li>
              </ol>
            </div>
          </section>
        )}

        <footer className="customer-footer">
          <p>
            Appeal Prepper is a self-service evidence product. It does not
            provide an appraisal, legal advice, or tax advice, and it does not
            guarantee an assessment reduction.
          </p>
        </footer>
      </div>
    </main>
  );
}

function DemoOrderControls({ orderId }: { orderId: string }) {
  const checkout = useCheckout({ id: CHECKOUT_ID });
  const order = useOrder({ id: orderId });
  const report = useReport({ id: orderId });
  const [paymentEventId] = useState(
    () => `demo-payment:${crypto.randomUUID()}`,
  );
  const [eventCreatedAt] = useState(() => Math.floor(Date.now() / 1000));
  const [isPaying, setIsPaying] = useState(false);
  const [paymentMessage, setPaymentMessage] = useState("");

  const orderState = order.useGet().response;
  const reportState = report.useGet().response;
  const isAuthorized =
    orderState !== undefined && orderState.status !== "awaiting_payment";
  const reportUrl = customerReportUrl(orderId);

  async function simulateVerifiedPayment() {
    setIsPaying(true);
    setPaymentMessage("");
    const { response, aborted } = await checkout.recordVerifiedPayment({
      providerEventId: paymentEventId,
      provider: "stripe_sandbox_simulator",
      orderId,
      amountCents: REPORT_PRICE_CENTS,
      currency: "usd",
      eventType: "checkout.session.completed",
      eventCreatedAt,
      livemode: false,
      productCode: "appeal_prepper_2026_report",
      checkoutSessionId: `cs_demo_${paymentEventId}`,
      paymentIntentId: `pi_demo_${paymentEventId}`,
      paymentStatus: "paid",
    });
    setIsPaying(false);

    if (aborted !== undefined) {
      setPaymentMessage(friendlyError(aborted));
    } else if (response?.duplicateEvent) {
      setPaymentMessage("Duplicate delivery safely ignored.");
    } else if (response?.orderAlreadyAuthorized) {
      setPaymentMessage("Already authorized; no second fulfillment started.");
    } else {
      setPaymentMessage("Verified payment accepted.");
    }
  }

  return (
    <section className="operator-order" aria-live="polite">
      <div className="operator-order__status">
        <div>
          <span>Order</span>
          <strong>{orderState?.status.replaceAll("_", " ") ?? "loading"}</strong>
        </div>
        <div>
          <span>Report</span>
          <strong>{reportState?.status.replaceAll("_", " ") ?? "loading"}</strong>
        </div>
      </div>
      <code>{orderId}</code>
      <div className="operator-actions">
        <button
          className="button button--primary"
          type="button"
          disabled={isPaying || isAuthorized}
          onClick={simulateVerifiedPayment}
        >
          {isPaying
            ? "Recording payment…"
            : isAuthorized
              ? "Payment recorded"
              : "Simulate verified payment"}
        </button>
        <a className="button button--secondary" href={reportUrl} target="_blank" rel="noreferrer">
          Open customer report
        </a>
      </div>
      <p>
        Open the customer report in two browser windows before recording the
        payment.
      </p>
      {paymentMessage ? <p className="operator-notice">{paymentMessage}</p> : null}
    </section>
  );
}

function DemoController() {
  const checkout = useCheckout({ id: CHECKOUT_ID });
  const [orderId, setOrderId] = useState<string | null>(orderIdFromUrl);
  const [isCreating, setIsCreating] = useState(false);
  const [createError, setCreateError] = useState("");

  async function createOrder(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setIsCreating(true);
    setCreateError("");

    const nextOrderId = `order:${crypto.randomUUID()}`;
    const { response, aborted } = await checkout.createOrder({
      orderId: nextOrderId,
      propertyLabel: "768 Bay St, San Francisco",
      reportYear: 2026,
      amountCents: REPORT_PRICE_CENTS,
      currency: "usd",
    });
    setIsCreating(false);

    if (aborted !== undefined) {
      setCreateError(friendlyError(aborted));
      return;
    }
    if (response) {
      setOrderId(response.orderId);
      const url = new URL(window.location.href);
      url.searchParams.set("orderId", response.orderId);
      window.history.replaceState({}, "", url);
    }
  }

  return (
    <main className="operator-page">
      <header className="operator-header">
        <div>
          <p className="eyebrow">Local operator surface</p>
          <h1>Paid-report demo controls</h1>
        </div>
        <a href="/">View customer page</a>
      </header>
      <section className="operator-panel">
        {orderId ? (
          <DemoOrderControls orderId={orderId} />
        ) : (
          <form onSubmit={createOrder}>
            <h2>Create a fresh demonstration order</h2>
            <p>
              This route is for local testing and hackathon demonstrations. It
              is not part of the customer experience.
            </p>
            <button
              className="button button--primary"
              type="submit"
              disabled={isCreating}
            >
              {isCreating ? "Creating order…" : "Create demo order"}
            </button>
            {createError ? <p className="notice notice--error">{createError}</p> : null}
          </form>
        )}
      </section>
    </main>
  );
}

export default function App() {
  if (window.location.pathname.replace(/\/+$/, "") === "/demo") {
    return <DemoController />;
  }

  const orderId = orderIdFromUrl();
  return orderId ? <CustomerReport orderId={orderId} /> : <ReportUnavailable />;
}
