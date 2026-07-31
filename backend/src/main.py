import asyncio
import logging

from paid_reports_servicers import (
    CheckoutServicer,
    OrderServicer,
    PaymentEventServicer,
    ReportServicer,
)
from reboot.aio.applications import Application


logging.basicConfig(level=logging.INFO)


async def main() -> None:
    await Application(
        servicers=[
            CheckoutServicer,
            OrderServicer,
            PaymentEventServicer,
            ReportServicer,
        ],
    ).run()


if __name__ == "__main__":
    asyncio.run(main())
