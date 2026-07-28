from decimal import Decimal
from typing import Any

from shared.decimal_utils import as_decimal, calculate_total


VALID_PAYMENT_METHODS = {"pix", "card", "cash"}
REQUIRED_ADDRESS_FIELDS = ("street", "number", "city", "state")
MAX_ORDER_TOTAL = Decimal("5000.00")


def validate_order_data(order: Any) -> tuple[bool, str]:
    if not isinstance(order, dict):
        return False, "ORDER_MUST_BE_AN_OBJECT"
    customer = order.get("customer")
    if not isinstance(customer, dict) or not str(customer.get("name", "")).strip():
        return False, "CUSTOMER_NAME_REQUIRED"
    items = order.get("items")
    if not isinstance(items, list) or not items:
        return False, "ITEMS_REQUIRED"
    address = order.get("address")
    if not isinstance(address, dict) or any(not str(address.get(field, "")).strip() for field in REQUIRED_ADDRESS_FIELDS):
        return False, "ADDRESS_INCOMPLETE"
    if order.get("paymentMethod") not in VALID_PAYMENT_METHODS:
        return False, "PAYMENT_METHOD_INVALID"
    for item in items:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            return False, "ITEM_NAME_REQUIRED"
        try:
            quantity = as_decimal(item.get("quantity"))
            unit_price = as_decimal(item.get("unitPrice"))
        except ValueError:
            return False, "ITEM_VALUE_INVALID"
        if quantity <= 0:
            return False, "ITEM_QUANTITY_INVALID"
        if unit_price <= 0:
            return False, "ITEM_UNIT_PRICE_INVALID"
    try:
        total = calculate_total(items)
    except (KeyError, ValueError):
        return False, "ITEM_VALUE_INVALID"
    if total > MAX_ORDER_TOTAL:
        return False, "ORDER_TOTAL_EXCEEDED"
    return True, "VALID"
