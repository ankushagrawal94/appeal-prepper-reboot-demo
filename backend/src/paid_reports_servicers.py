import json

from appeal_prepper.v1.paid_reports import (
    InvalidOrderError,
    PaymentEventConflictError,
    PaymentMismatchError,
    ReportComparable,
    UnknownOrderError,
)
from appeal_prepper.v1.paid_reports_rbt import (
    Checkout,
    Order,
    PaymentEvent,
    Report,
)
from reboot.aio.auth.authorizers import allow
from reboot.aio.contexts import (
    ReaderContext,
    TransactionContext,
    WorkflowContext,
    WriterContext,
)
from reboot.aio.workflows import at_least_once
from report_generator import generate_paid_report


AWAITING_PAYMENT = "awaiting_payment"
PAYMENT_AUTHORIZED = "payment_authorized"
GENERATING_REPORT = "generating_report"
READY = "ready"
PENDING_PAYMENT = "pending_payment"


def _normalized_currency(currency: str) -> str:
    return currency.strip().lower()


def _validate_order(
    *,
    order_id: str,
    property_label: str,
    report_year: int,
    amount_cents: int,
    currency: str,
) -> None:
    if not order_id.strip():
        raise ValueError("order_id is required")
    if not property_label.strip():
        raise ValueError("property_label is required")
    if report_year != 2026:
        raise ValueError("only the 2026 report is supported")
    if amount_cents <= 0:
        raise ValueError("amount_cents must be positive")
    if not _normalized_currency(currency):
        raise ValueError("currency is required")


class CheckoutServicer(Checkout.Servicer):
    def authorizer(self):
        # This hackathon surface is intentionally anonymous. Replace this
        # demo-wide rule with method-specific customer and webhook identity
        # before serving the paid product in production.
        return allow()

    async def create_order(
        self,
        context: TransactionContext,
        request: Checkout.CreateOrderRequest,
    ) -> Checkout.CreateOrderResponse:
        try:
            _validate_order(
                order_id=request.order_id,
                property_label=request.property_label,
                report_year=request.report_year,
                amount_cents=request.amount_cents,
                currency=request.currency,
            )
        except ValueError as error:
            raise Checkout.CreateOrderAborted(
                InvalidOrderError(reason=str(error)),
            ) from error

        currency = _normalized_currency(request.currency)
        self.state.schema_version = 1

        try:
            await Order.open(
                context,
                request.order_id,
                property_label=request.property_label.strip(),
                report_year=request.report_year,
                amount_cents=request.amount_cents,
                currency=currency,
            )
            await Report.open(
                context,
                request.order_id,
                order_id=request.order_id,
            )
        except (Order.OpenAborted, Report.OpenAborted) as aborted:
            order_error = aborted.error
            if isinstance(order_error, InvalidOrderError):
                raise Checkout.CreateOrderAborted(order_error) from aborted
            raise

        return Checkout.CreateOrderResponse(
            order_id=request.order_id,
            report_id=request.order_id,
        )

    async def record_verified_payment(
        self,
        context: TransactionContext,
        request: Checkout.RecordVerifiedPaymentRequest,
    ) -> Checkout.RecordVerifiedPaymentResponse:
        try:
            response = await PaymentEvent.ref(
                request.provider_event_id,
            ).record(
                context,
                provider=request.provider,
                order_id=request.order_id,
                amount_cents=request.amount_cents,
                currency=request.currency,
                event_type=request.event_type,
                event_created_at=request.event_created_at,
                livemode=request.livemode,
                product_code=request.product_code,
                checkout_session_id=request.checkout_session_id,
                payment_intent_id=request.payment_intent_id,
                payment_status=request.payment_status,
            )
        except PaymentEvent.RecordAborted as aborted:
            payment_error = aborted.error
            if isinstance(
                payment_error,
                (
                    UnknownOrderError,
                    PaymentMismatchError,
                    PaymentEventConflictError,
                ),
            ):
                raise Checkout.RecordVerifiedPaymentAborted(
                    payment_error,
                ) from aborted
            raise

        return Checkout.RecordVerifiedPaymentResponse(
            duplicate_event=response.duplicate_event,
            order_already_authorized=response.order_already_authorized,
            fulfillment_scheduled=response.fulfillment_scheduled,
        )


class OrderServicer(Order.Servicer):
    def authorizer(self):
        # See CheckoutServicer.authorizer.
        return allow()

    async def open(
        self,
        context: WriterContext,
        request: Order.OpenRequest,
    ) -> None:
        order_id = self.ref().state_id
        try:
            _validate_order(
                order_id=order_id,
                property_label=request.property_label,
                report_year=request.report_year,
                amount_cents=request.amount_cents,
                currency=request.currency,
            )
        except ValueError as error:
            raise Order.OpenAborted(
                InvalidOrderError(reason=str(error)),
            ) from error

        currency = _normalized_currency(request.currency)
        if context.constructor:
            self.state.order_id = order_id
            self.state.report_id = order_id
            self.state.property_label = request.property_label.strip()
            self.state.report_year = request.report_year
            self.state.amount_cents = request.amount_cents
            self.state.currency = currency
            self.state.status = AWAITING_PAYMENT
            return

        matches_existing_order = (
            self.state.property_label == request.property_label.strip()
            and self.state.report_year == request.report_year
            and self.state.amount_cents == request.amount_cents
            and self.state.currency == currency
        )
        if not matches_existing_order:
            raise Order.OpenAborted(
                InvalidOrderError(
                    reason="order_id already exists with different details",
                ),
            )

    async def get(
        self,
        context: ReaderContext,
    ) -> Order.GetResponse:
        return Order.GetResponse(
            order_id=self.state.order_id,
            report_id=self.state.report_id,
            property_label=self.state.property_label,
            report_year=self.state.report_year,
            amount_cents=self.state.amount_cents,
            currency=self.state.currency,
            status=self.state.status,
            authorization_source=self.state.authorization_source,
            payment_event_id=self.state.payment_event_id,
            artifact_ref=self.state.artifact_ref,
        )

    async def authorize_payment(
        self,
        context: WriterContext,
        request: Order.AuthorizePaymentRequest,
    ) -> Order.AuthorizePaymentResponse:
        if not self.state.order_id:
            raise Order.AuthorizePaymentAborted(
                UnknownOrderError(order_id=self.ref().state_id),
            )

        received_currency = _normalized_currency(request.currency)
        if (
            request.amount_cents != self.state.amount_cents
            or received_currency != self.state.currency
        ):
            raise Order.AuthorizePaymentAborted(
                PaymentMismatchError(
                    expected_amount_cents=self.state.amount_cents,
                    received_amount_cents=request.amount_cents,
                    expected_currency=self.state.currency,
                    received_currency=received_currency,
                ),
            )

        if self.state.status != AWAITING_PAYMENT:
            return Order.AuthorizePaymentResponse(
                already_authorized=True,
                fulfillment_scheduled=False,
            )

        self.state.status = PAYMENT_AUTHORIZED
        self.state.authorization_source = request.authorization_source
        self.state.payment_event_id = request.payment_event_id
        await self.ref().schedule().fulfill(context)
        return Order.AuthorizePaymentResponse(
            already_authorized=False,
            fulfillment_scheduled=True,
        )

    async def start_fulfillment(
        self,
        context: TransactionContext,
    ) -> None:
        if self.state.status == READY:
            return
        if self.state.status not in (PAYMENT_AUTHORIZED, GENERATING_REPORT):
            return

        self.state.status = GENERATING_REPORT
        await Report.ref(self.state.report_id).mark_generating(context)

    async def complete_fulfillment(
        self,
        context: TransactionContext,
        request: Order.CompleteFulfillmentRequest,
    ) -> None:
        if self.state.status == READY:
            return
        if self.state.status != GENERATING_REPORT:
            return

        self.state.status = READY
        self.state.artifact_ref = request.artifact_ref
        await Report.ref(self.state.report_id).complete(
            context,
            artifact_ref=request.artifact_ref,
            summary=request.summary,
            subject_label=request.subject_label,
            subject_apn=request.subject_apn,
            assessment_summary=request.assessment_summary,
            appeal_signal=request.appeal_signal,
            supported_range=request.supported_range,
            comparables=request.comparables,
            evidence_checklist=request.evidence_checklist,
            next_steps=request.next_steps,
            data_version=request.data_version,
            evidence_cutoff=request.evidence_cutoff,
            limitations=request.limitations,
        )

    @classmethod
    async def fulfill(
        cls,
        context: WorkflowContext,
    ) -> None:
        order = Order.ref(context.state_id)
        await order.per_workflow(
            "Mark report generation started",
        ).start_fulfillment(context)

        async def generate() -> str:
            return await generate_paid_report(context.state_id)

        generated_json = await at_least_once(
            "Generate paid report artifact",
            context,
            generate,
        )
        generated = json.loads(generated_json)
        comparables = [
            ReportComparable(
                address=item["address"],
                event_date=item["event_date"],
                value=item["value"],
                recorded_facts=item["recorded_facts"],
                source=item["source"],
            )
            for item in generated["comparables"]
        ]
        await order.per_workflow(
            "Commit generated report",
        ).complete_fulfillment(
            context,
            artifact_ref=generated["artifact_ref"],
            summary=generated["summary"],
            subject_label=generated["subject_label"],
            subject_apn=generated["subject_apn"],
            assessment_summary=generated["assessment_summary"],
            appeal_signal=generated["appeal_signal"],
            supported_range=generated["supported_range"],
            comparables=comparables,
            evidence_checklist=generated["evidence_checklist"],
            next_steps=generated["next_steps"],
            data_version=generated["data_version"],
            evidence_cutoff=generated["evidence_cutoff"],
            limitations=generated["limitations"],
        )


class PaymentEventServicer(PaymentEvent.Servicer):
    def authorizer(self):
        # The demo button needs anonymous access. The production Stripe
        # webhook adapter must be the only caller allowed to record events.
        return allow()

    async def record(
        self,
        context: TransactionContext,
        request: PaymentEvent.RecordRequest,
    ) -> PaymentEvent.RecordResponse:
        provider_event_id = self.ref().state_id
        provider = request.provider.strip().lower()
        currency = _normalized_currency(request.currency)

        if self.state.provider_event_id:
            same_event = (
                self.state.provider == provider
                and self.state.order_id == request.order_id
                and self.state.amount_cents == request.amount_cents
                and self.state.currency == currency
                and self.state.event_type == request.event_type
                and self.state.event_created_at == request.event_created_at
                and self.state.livemode == request.livemode
                and self.state.product_code == request.product_code
                and self.state.checkout_session_id
                == request.checkout_session_id
                and self.state.payment_intent_id == request.payment_intent_id
                and self.state.payment_status == request.payment_status
            )
            if not same_event:
                raise PaymentEvent.RecordAborted(
                    PaymentEventConflictError(
                        provider_event_id=provider_event_id,
                    ),
                )
            return PaymentEvent.RecordResponse(
                duplicate_event=True,
                order_already_authorized=self.state.order_already_authorized,
                fulfillment_scheduled=self.state.fulfillment_scheduled,
            )

        self.state.provider_event_id = provider_event_id
        self.state.provider = provider
        self.state.order_id = request.order_id
        self.state.amount_cents = request.amount_cents
        self.state.currency = currency
        self.state.event_type = request.event_type
        self.state.event_created_at = request.event_created_at
        self.state.livemode = request.livemode
        self.state.product_code = request.product_code
        self.state.checkout_session_id = request.checkout_session_id
        self.state.payment_intent_id = request.payment_intent_id
        self.state.payment_status = request.payment_status

        try:
            authorization = await Order.ref(
                request.order_id,
            ).authorize_payment(
                context,
                payment_event_id=provider_event_id,
                authorization_source=provider,
                amount_cents=request.amount_cents,
                currency=currency,
            )
        except Order.AuthorizePaymentAborted as aborted:
            error = aborted.error
            if isinstance(error, (UnknownOrderError, PaymentMismatchError)):
                raise PaymentEvent.RecordAborted(error) from aborted
            raise

        self.state.order_already_authorized = (
            authorization.already_authorized
        )
        self.state.fulfillment_scheduled = (
            authorization.fulfillment_scheduled
        )
        return PaymentEvent.RecordResponse(
            duplicate_event=False,
            order_already_authorized=authorization.already_authorized,
            fulfillment_scheduled=authorization.fulfillment_scheduled,
        )

    async def get(
        self,
        context: ReaderContext,
    ) -> PaymentEvent.GetResponse:
        return PaymentEvent.GetResponse(
            provider_event_id=self.state.provider_event_id,
            provider=self.state.provider,
            order_id=self.state.order_id,
            amount_cents=self.state.amount_cents,
            currency=self.state.currency,
            fulfillment_scheduled=self.state.fulfillment_scheduled,
            order_already_authorized=self.state.order_already_authorized,
            event_type=self.state.event_type,
            event_created_at=self.state.event_created_at,
            livemode=self.state.livemode,
            product_code=self.state.product_code,
            checkout_session_id=self.state.checkout_session_id,
            payment_intent_id=self.state.payment_intent_id,
            payment_status=self.state.payment_status,
        )


class ReportServicer(Report.Servicer):
    def authorizer(self):
        # See CheckoutServicer.authorizer.
        return allow()

    async def open(
        self,
        context: WriterContext,
        request: Report.OpenRequest,
    ) -> None:
        report_id = self.ref().state_id
        if not request.order_id:
            raise Report.OpenAborted(
                InvalidOrderError(reason="order_id is required"),
            )

        if context.constructor:
            self.state.report_id = report_id
            self.state.order_id = request.order_id
            self.state.status = PENDING_PAYMENT
            return

        if self.state.order_id != request.order_id:
            raise Report.OpenAborted(
                InvalidOrderError(
                    reason="report_id already exists for another order",
                ),
            )

    async def get(
        self,
        context: ReaderContext,
    ) -> Report.GetResponse:
        return Report.GetResponse(
            report_id=self.state.report_id,
            order_id=self.state.order_id,
            status=self.state.status,
            artifact_ref=self.state.artifact_ref,
            summary=self.state.summary,
            subject_label=self.state.subject_label,
            subject_apn=self.state.subject_apn,
            assessment_summary=self.state.assessment_summary,
            appeal_signal=self.state.appeal_signal,
            supported_range=self.state.supported_range,
            comparables=self.state.comparables,
            evidence_checklist=self.state.evidence_checklist,
            next_steps=self.state.next_steps,
            data_version=self.state.data_version,
            evidence_cutoff=self.state.evidence_cutoff,
            limitations=self.state.limitations,
        )

    async def mark_generating(
        self,
        context: WriterContext,
    ) -> None:
        if self.state.status != READY:
            self.state.status = GENERATING_REPORT

    async def complete(
        self,
        context: WriterContext,
        request: Report.CompleteRequest,
    ) -> None:
        if self.state.status == READY:
            return
        self.state.status = READY
        self.state.artifact_ref = request.artifact_ref
        self.state.summary = request.summary
        self.state.subject_label = request.subject_label
        self.state.subject_apn = request.subject_apn
        self.state.assessment_summary = request.assessment_summary
        self.state.appeal_signal = request.appeal_signal
        self.state.supported_range = request.supported_range
        self.state.comparables = request.comparables
        self.state.evidence_checklist = request.evidence_checklist
        self.state.next_steps = request.next_steps
        self.state.data_version = request.data_version
        self.state.evidence_cutoff = request.evidence_cutoff
        self.state.limitations = request.limitations
