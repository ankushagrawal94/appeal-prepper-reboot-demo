from reboot.api import (
    API,
    Field,
    Methods,
    Model,
    Reader,
    Transaction,
    Type,
    Workflow,
    Writer,
)


class InvalidOrderError(Model):
    reason: str = Field(tag=1, default="")


class UnknownOrderError(Model):
    order_id: str = Field(tag=1, default="")


class PaymentMismatchError(Model):
    expected_amount_cents: int = Field(tag=1, default=0)
    received_amount_cents: int = Field(tag=2, default=0)
    expected_currency: str = Field(tag=3, default="")
    received_currency: str = Field(tag=4, default="")


class PaymentEventConflictError(Model):
    provider_event_id: str = Field(tag=1, default="")


class ReportComparable(Model):
    address: str = Field(tag=1, default="")
    event_date: str = Field(tag=2, default="")
    value: str = Field(tag=3, default="")
    recorded_facts: str = Field(tag=4, default="")
    source: str = Field(tag=5, default="")


class CheckoutState(Model):
    schema_version: int = Field(tag=1, default=0)


class CreateOrderRequest(Model):
    order_id: str = Field(tag=1, default="")
    property_label: str = Field(tag=2, default="")
    report_year: int = Field(tag=3, default=0)
    amount_cents: int = Field(tag=4, default=0)
    currency: str = Field(tag=5, default="")


class CreateOrderResponse(Model):
    order_id: str = Field(tag=1, default="")
    report_id: str = Field(tag=2, default="")


class RecordVerifiedPaymentRequest(Model):
    provider_event_id: str = Field(tag=1, default="")
    provider: str = Field(tag=2, default="")
    order_id: str = Field(tag=3, default="")
    amount_cents: int = Field(tag=4, default=0)
    currency: str = Field(tag=5, default="")
    event_type: str = Field(tag=6, default="")
    event_created_at: int = Field(tag=7, default=0)
    livemode: bool = Field(tag=8, default=False)
    product_code: str = Field(tag=9, default="")
    checkout_session_id: str = Field(tag=10, default="")
    payment_intent_id: str = Field(tag=11, default="")
    payment_status: str = Field(tag=12, default="")


class OrderState(Model):
    order_id: str = Field(tag=1, default="")
    report_id: str = Field(tag=2, default="")
    property_label: str = Field(tag=3, default="")
    report_year: int = Field(tag=4, default=0)
    amount_cents: int = Field(tag=5, default=0)
    currency: str = Field(tag=6, default="")
    status: str = Field(tag=7, default="")
    authorization_source: str = Field(tag=8, default="")
    payment_event_id: str = Field(tag=9, default="")
    artifact_ref: str = Field(tag=10, default="")


class OpenOrderRequest(Model):
    property_label: str = Field(tag=1, default="")
    report_year: int = Field(tag=2, default=0)
    amount_cents: int = Field(tag=3, default=0)
    currency: str = Field(tag=4, default="")


class OrderResponse(Model):
    order_id: str = Field(tag=1, default="")
    report_id: str = Field(tag=2, default="")
    property_label: str = Field(tag=3, default="")
    report_year: int = Field(tag=4, default=0)
    amount_cents: int = Field(tag=5, default=0)
    currency: str = Field(tag=6, default="")
    status: str = Field(tag=7, default="")
    authorization_source: str = Field(tag=8, default="")
    payment_event_id: str = Field(tag=9, default="")
    artifact_ref: str = Field(tag=10, default="")


class AuthorizePaymentRequest(Model):
    payment_event_id: str = Field(tag=1, default="")
    authorization_source: str = Field(tag=2, default="")
    amount_cents: int = Field(tag=3, default=0)
    currency: str = Field(tag=4, default="")


class AuthorizePaymentResponse(Model):
    already_authorized: bool = Field(tag=1, default=False)
    fulfillment_scheduled: bool = Field(tag=2, default=False)


class CompleteFulfillmentRequest(Model):
    artifact_ref: str = Field(tag=1, default="")
    summary: str = Field(tag=2, default="")
    subject_label: str = Field(tag=3, default="")
    subject_apn: str = Field(tag=4, default="")
    assessment_summary: str = Field(tag=5, default="")
    appeal_signal: str = Field(tag=6, default="")
    supported_range: str = Field(tag=7, default="")
    comparables: list[ReportComparable] = Field(
        tag=8,
        default_factory=list,
    )
    evidence_checklist: list[str] = Field(tag=9, default_factory=list)
    next_steps: list[str] = Field(tag=10, default_factory=list)
    data_version: str = Field(tag=11, default="")
    evidence_cutoff: str = Field(tag=12, default="")
    limitations: list[str] = Field(tag=13, default_factory=list)


class PaymentEventState(Model):
    provider_event_id: str = Field(tag=1, default="")
    provider: str = Field(tag=2, default="")
    order_id: str = Field(tag=3, default="")
    amount_cents: int = Field(tag=4, default=0)
    currency: str = Field(tag=5, default="")
    fulfillment_scheduled: bool = Field(tag=6, default=False)
    order_already_authorized: bool = Field(tag=7, default=False)
    event_type: str = Field(tag=8, default="")
    event_created_at: int = Field(tag=9, default=0)
    livemode: bool = Field(tag=10, default=False)
    product_code: str = Field(tag=11, default="")
    checkout_session_id: str = Field(tag=12, default="")
    payment_intent_id: str = Field(tag=13, default="")
    payment_status: str = Field(tag=14, default="")


class RecordPaymentEventRequest(Model):
    provider: str = Field(tag=1, default="")
    order_id: str = Field(tag=2, default="")
    amount_cents: int = Field(tag=3, default=0)
    currency: str = Field(tag=4, default="")
    event_type: str = Field(tag=5, default="")
    event_created_at: int = Field(tag=6, default=0)
    livemode: bool = Field(tag=7, default=False)
    product_code: str = Field(tag=8, default="")
    checkout_session_id: str = Field(tag=9, default="")
    payment_intent_id: str = Field(tag=10, default="")
    payment_status: str = Field(tag=11, default="")


class RecordPaymentEventResponse(Model):
    duplicate_event: bool = Field(tag=1, default=False)
    order_already_authorized: bool = Field(tag=2, default=False)
    fulfillment_scheduled: bool = Field(tag=3, default=False)


class PaymentEventResponse(Model):
    provider_event_id: str = Field(tag=1, default="")
    provider: str = Field(tag=2, default="")
    order_id: str = Field(tag=3, default="")
    amount_cents: int = Field(tag=4, default=0)
    currency: str = Field(tag=5, default="")
    fulfillment_scheduled: bool = Field(tag=6, default=False)
    order_already_authorized: bool = Field(tag=7, default=False)
    event_type: str = Field(tag=8, default="")
    event_created_at: int = Field(tag=9, default=0)
    livemode: bool = Field(tag=10, default=False)
    product_code: str = Field(tag=11, default="")
    checkout_session_id: str = Field(tag=12, default="")
    payment_intent_id: str = Field(tag=13, default="")
    payment_status: str = Field(tag=14, default="")


class ReportState(Model):
    report_id: str = Field(tag=1, default="")
    order_id: str = Field(tag=2, default="")
    status: str = Field(tag=3, default="")
    artifact_ref: str = Field(tag=4, default="")
    summary: str = Field(tag=5, default="")
    subject_label: str = Field(tag=6, default="")
    subject_apn: str = Field(tag=7, default="")
    assessment_summary: str = Field(tag=8, default="")
    appeal_signal: str = Field(tag=9, default="")
    supported_range: str = Field(tag=10, default="")
    comparables: list[ReportComparable] = Field(
        tag=11,
        default_factory=list,
    )
    evidence_checklist: list[str] = Field(tag=12, default_factory=list)
    next_steps: list[str] = Field(tag=13, default_factory=list)
    data_version: str = Field(tag=14, default="")
    evidence_cutoff: str = Field(tag=15, default="")
    limitations: list[str] = Field(tag=16, default_factory=list)


class OpenReportRequest(Model):
    order_id: str = Field(tag=1, default="")


class CompleteReportRequest(Model):
    artifact_ref: str = Field(tag=1, default="")
    summary: str = Field(tag=2, default="")
    subject_label: str = Field(tag=3, default="")
    subject_apn: str = Field(tag=4, default="")
    assessment_summary: str = Field(tag=5, default="")
    appeal_signal: str = Field(tag=6, default="")
    supported_range: str = Field(tag=7, default="")
    comparables: list[ReportComparable] = Field(
        tag=8,
        default_factory=list,
    )
    evidence_checklist: list[str] = Field(tag=9, default_factory=list)
    next_steps: list[str] = Field(tag=10, default_factory=list)
    data_version: str = Field(tag=11, default="")
    evidence_cutoff: str = Field(tag=12, default="")
    limitations: list[str] = Field(tag=13, default_factory=list)


class ReportResponse(Model):
    report_id: str = Field(tag=1, default="")
    order_id: str = Field(tag=2, default="")
    status: str = Field(tag=3, default="")
    artifact_ref: str = Field(tag=4, default="")
    summary: str = Field(tag=5, default="")
    subject_label: str = Field(tag=6, default="")
    subject_apn: str = Field(tag=7, default="")
    assessment_summary: str = Field(tag=8, default="")
    appeal_signal: str = Field(tag=9, default="")
    supported_range: str = Field(tag=10, default="")
    comparables: list[ReportComparable] = Field(
        tag=11,
        default_factory=list,
    )
    evidence_checklist: list[str] = Field(tag=12, default_factory=list)
    next_steps: list[str] = Field(tag=13, default_factory=list)
    data_version: str = Field(tag=14, default="")
    evidence_cutoff: str = Field(tag=15, default="")
    limitations: list[str] = Field(tag=16, default_factory=list)


api = API(
    Checkout=Type(
        state=CheckoutState,
        methods=Methods(
            create_order=Transaction(
                request=CreateOrderRequest,
                response=CreateOrderResponse,
                errors=[InvalidOrderError],
                mcp=None,
            ),
            record_verified_payment=Transaction(
                request=RecordVerifiedPaymentRequest,
                response=RecordPaymentEventResponse,
                errors=[
                    UnknownOrderError,
                    PaymentMismatchError,
                    PaymentEventConflictError,
                ],
                mcp=None,
            ),
        ),
    ),
    Order=Type(
        state=OrderState,
        methods=Methods(
            open=Writer(
                request=OpenOrderRequest,
                response=None,
                errors=[InvalidOrderError],
                factory=True,
                mcp=None,
            ),
            get=Reader(
                request=None,
                response=OrderResponse,
                mcp=None,
            ),
            authorize_payment=Writer(
                request=AuthorizePaymentRequest,
                response=AuthorizePaymentResponse,
                errors=[UnknownOrderError, PaymentMismatchError],
                mcp=None,
            ),
            start_fulfillment=Transaction(
                request=None,
                response=None,
                mcp=None,
            ),
            complete_fulfillment=Transaction(
                request=CompleteFulfillmentRequest,
                response=None,
                mcp=None,
            ),
            fulfill=Workflow(
                request=None,
                response=None,
                mcp=None,
            ),
        ),
    ),
    PaymentEvent=Type(
        state=PaymentEventState,
        methods=Methods(
            record=Transaction(
                request=RecordPaymentEventRequest,
                response=RecordPaymentEventResponse,
                errors=[
                    UnknownOrderError,
                    PaymentMismatchError,
                    PaymentEventConflictError,
                ],
                mcp=None,
            ),
            get=Reader(
                request=None,
                response=PaymentEventResponse,
                mcp=None,
            ),
        ),
    ),
    Report=Type(
        state=ReportState,
        methods=Methods(
            open=Writer(
                request=OpenReportRequest,
                response=None,
                errors=[InvalidOrderError],
                factory=True,
                mcp=None,
            ),
            get=Reader(
                request=None,
                response=ReportResponse,
                mcp=None,
            ),
            mark_generating=Writer(
                request=None,
                response=None,
                mcp=None,
            ),
            complete=Writer(
                request=CompleteReportRequest,
                response=None,
                mcp=None,
            ),
        ),
    ),
)
