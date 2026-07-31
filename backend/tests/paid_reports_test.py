import asyncio
import unittest
from unittest import mock

from appeal_prepper.v1.paid_reports import PaymentMismatchError
from appeal_prepper.v1.paid_reports_rbt import (
    Checkout,
    Order,
    Report,
)
from paid_reports_servicers import (
    CheckoutServicer,
    OrderServicer,
    PaymentEventServicer,
    ReportServicer,
)
from reboot.aio.applications import Application
from reboot.aio.external import ExternalContext
from reboot.aio.tests import Reboot
from report_generator import generate_paid_report as real_generate_paid_report


CHECKOUT_ID = "test-paid-report-checkout"
AMOUNT_CENTS = 1000


def application() -> Application:
    return Application(
        servicers=[
            CheckoutServicer,
            OrderServicer,
            PaymentEventServicer,
            ReportServicer,
        ],
    )


class TestPaidReportFlow(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        self.rbt = Reboot()
        await self.rbt.start()

    async def asyncTearDown(self) -> None:
        await self.rbt.stop()

    def context(self) -> ExternalContext:
        return self.rbt.create_external_context(name=f"test-{self.id()}")

    async def create_order(
        self,
        context: ExternalContext,
        *,
        suffix: str,
    ) -> str:
        order_id = f"order-{self.id()}-{suffix}"
        response = await Checkout.ref(CHECKOUT_ID).create_order(
            context,
            order_id=order_id,
            property_label="123 Main Street, San Francisco",
            report_year=2026,
            amount_cents=AMOUNT_CENTS,
            currency="usd",
        )
        self.assertEqual(response.order_id, order_id)
        self.assertEqual(response.report_id, order_id)
        return order_id

    async def wait_for_ready(
        self,
        context: ExternalContext,
        order_id: str,
    ) -> Report.GetResponse:
        subscription = Report.ref(order_id).reactively().get(context)
        while True:
            response = await asyncio.wait_for(
                anext(subscription),
                timeout=15,
            )
            if response.status == "ready":
                return response

    async def test_duplicate_payment_event_fulfills_once(self) -> None:
        await self.rbt.up(application())
        context = self.context()
        order_id = await self.create_order(context, suffix="duplicate")
        event_id = f"evt-{self.id()}-same"

        first = await Checkout.ref(CHECKOUT_ID).record_verified_payment(
            context,
            provider_event_id=event_id,
            provider="stripe_sandbox",
            order_id=order_id,
            amount_cents=AMOUNT_CENTS,
            currency="usd",
        )
        self.assertFalse(first.duplicate_event)
        self.assertTrue(first.fulfillment_scheduled)

        duplicate = await Checkout.ref(CHECKOUT_ID).record_verified_payment(
            context,
            provider_event_id=event_id,
            provider="stripe_sandbox",
            order_id=order_id,
            amount_cents=AMOUNT_CENTS,
            currency="usd",
        )
        self.assertTrue(duplicate.duplicate_event)
        self.assertTrue(duplicate.fulfillment_scheduled)

        report = await self.wait_for_ready(context, order_id)
        order = await Order.ref(order_id).get(context)
        self.assertEqual(order.status, "ready")
        self.assertEqual(
            report.artifact_ref,
            f"appeal-prepper://reports/{order_id}/2026",
        )

    async def test_second_successful_event_does_not_schedule_again(
        self,
    ) -> None:
        await self.rbt.up(application())
        context = self.context()
        order_id = await self.create_order(context, suffix="two-events")

        await Checkout.ref(CHECKOUT_ID).record_verified_payment(
            context,
            provider_event_id=f"evt-{self.id()}-first",
            provider="stripe_sandbox",
            order_id=order_id,
            amount_cents=AMOUNT_CENTS,
            currency="usd",
        )
        second = await Checkout.ref(CHECKOUT_ID).record_verified_payment(
            context,
            provider_event_id=f"evt-{self.id()}-second",
            provider="stripe_sandbox",
            order_id=order_id,
            amount_cents=AMOUNT_CENTS,
            currency="usd",
        )

        self.assertFalse(second.duplicate_event)
        self.assertTrue(second.order_already_authorized)
        self.assertFalse(second.fulfillment_scheduled)
        await self.wait_for_ready(context, order_id)

    async def test_ready_report_contains_product_snapshot(self) -> None:
        await self.rbt.up(application())
        context = self.context()
        order_id = await self.create_order(context, suffix="snapshot")

        await Checkout.ref(CHECKOUT_ID).record_verified_payment(
            context,
            provider_event_id=f"evt-{self.id()}-snapshot",
            provider="stripe_sandbox",
            order_id=order_id,
            amount_cents=AMOUNT_CENTS,
            currency="usd",
        )
        report = await self.wait_for_ready(context, order_id)

        self.assertEqual(report.subject_label, "768 Bay St, San Francisco")
        self.assertEqual(report.subject_apn, "0027-064")
        self.assertEqual(report.supported_range, "$1.92M–$2.64M")
        self.assertIn("No current appeal signal", report.appeal_signal)
        self.assertEqual(len(report.comparables), 3)
        self.assertEqual(report.comparables[0].address, "935 Filbert St #4")
        self.assertEqual(len(report.evidence_checklist), 3)
        self.assertEqual(len(report.next_steps), 3)
        self.assertEqual(report.evidence_cutoff, "March 31, 2026")
        self.assertIn(
            "appeal-prepper-current-year-evidence-v1",
            report.data_version,
        )

    async def test_mismatched_payment_changes_no_business_state(
        self,
    ) -> None:
        await self.rbt.up(application())
        context = self.context()
        order_id = await self.create_order(context, suffix="mismatch")

        with self.assertRaises(
            Checkout.RecordVerifiedPaymentAborted,
        ) as caught:
            await Checkout.ref(CHECKOUT_ID).record_verified_payment(
                context,
                provider_event_id=f"evt-{self.id()}-wrong-amount",
                provider="stripe_sandbox",
                order_id=order_id,
                amount_cents=AMOUNT_CENTS + 1,
                currency="usd",
            )
        error = caught.exception.error
        assert isinstance(error, PaymentMismatchError)
        self.assertEqual(error.expected_amount_cents, AMOUNT_CENTS)

        order = await Order.ref(order_id).get(context)
        report = await Report.ref(order_id).get(context)
        self.assertEqual(order.status, "awaiting_payment")
        self.assertEqual(report.status, "pending_payment")

    async def test_fulfillment_converges_after_server_crash(
        self,
    ) -> None:
        generator_started = asyncio.Event()
        app_is_down = asyncio.Event()

        async def stalling_generator(order_id: str) -> str:
            generator_started.set()
            await app_is_down.wait()
            return await real_generate_paid_report(order_id)

        with mock.patch(
            "paid_reports_servicers.generate_paid_report",
            stalling_generator,
        ):
            revision = await self.rbt.up(application())
            context = self.context()
            order_id = await self.create_order(context, suffix="crash")

            await Checkout.ref(CHECKOUT_ID).record_verified_payment(
                context,
                provider_event_id=f"evt-{self.id()}-crash",
                provider="stripe_sandbox",
                order_id=order_id,
                amount_cents=AMOUNT_CENTS,
                currency="usd",
            )
            await asyncio.wait_for(generator_started.wait(), timeout=15)

            await self.rbt.down()
            app_is_down.set()
            await self.rbt.up(revision=revision)

            report = await self.wait_for_ready(context, order_id)

        order = await Order.ref(order_id).get(context)
        self.assertEqual(order.status, "ready")
        self.assertEqual(report.status, "ready")
        self.assertEqual(order.artifact_ref, report.artifact_ref)
        self.assertEqual(
            report.artifact_ref,
            f"appeal-prepper://reports/{order_id}/2026",
        )
