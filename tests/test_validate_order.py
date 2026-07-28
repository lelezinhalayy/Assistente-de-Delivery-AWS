from validate_order.app import lambda_handler


def test_validate_order_handler_returns_valid_result() -> None:
    event = {
        "order": {
            "orderId": "order-1",
            "customer": {"name": "Willie"},
            "items": [{"name": "Pizza", "quantity": 1, "unitPrice": 40}],
            "address": {"street": "Rua A", "number": "1", "city": "São Paulo", "state": "SP"},
            "paymentMethod": "card",
        }
    }
    assert lambda_handler(event, None) == {"valid": True, "reason": "VALID", "total": 40.0}
