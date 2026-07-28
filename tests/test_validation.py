import pytest

from shared.validation import validate_order_data


def valid_order() -> dict:
    return {
        "customer": {"name": "Willie"},
        "items": [{"name": "Hambúrguer", "quantity": 2, "unitPrice": 25.9}],
        "address": {"street": "Rua A", "number": "1", "city": "Ribeirão Preto", "state": "SP"},
        "paymentMethod": "pix",
    }


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"customer": {"name": ""}}, "CUSTOMER_NAME_REQUIRED"),
        ({"items": []}, "ITEMS_REQUIRED"),
        ({"items": [{"name": "X", "quantity": 0, "unitPrice": 1}]}, "ITEM_QUANTITY_INVALID"),
        ({"items": [{"name": "X", "quantity": 1, "unitPrice": 0}]}, "ITEM_UNIT_PRICE_INVALID"),
        ({"address": {"street": "Rua A"}}, "ADDRESS_INCOMPLETE"),
        ({"paymentMethod": "boleto"}, "PAYMENT_METHOD_INVALID"),
        ({"items": [{"name": "X", "quantity": 1, "unitPrice": 5000.01}]}, "ORDER_TOTAL_EXCEEDED"),
    ],
)
def test_invalid_orders(change: dict, reason: str) -> None:
    order = valid_order()
    order.update(change)
    assert validate_order_data(order) == (False, reason)


def test_valid_order() -> None:
    assert validate_order_data(valid_order()) == (True, "VALID")
