import logging
from typing import Any

from shared.decimal_utils import calculate_total
from shared.logging_utils import log_event
from shared.validation import validate_order_data


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    order = event.get("order", event)
    valid, reason = validate_order_data(order)
    log_event(logger, logging.INFO, "order_validated", orderId=order.get("orderId") if isinstance(order, dict) else None, valid=valid, reason=reason)
    result: dict[str, Any] = {"valid": valid, "reason": reason}
    if valid:
        result["total"] = float(calculate_total(order["items"]))
    return result
