import logging
from typing import Any

from shared.logging_utils import log_event


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    order = event.get("order", event)
    failure_requested = order.get("simulatePaymentFailure", False) is True if isinstance(order, dict) else False
    approved = not failure_requested
    log_event(logger, logging.INFO, "payment_simulated", orderId=order.get("orderId") if isinstance(order, dict) else None, approved=approved)
    return {"approved": approved, "status": "PAYMENT_APPROVED" if approved else "PAYMENT_FAILED"}
