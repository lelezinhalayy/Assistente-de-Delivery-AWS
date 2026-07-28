from process_payment.app import lambda_handler


def test_payment_approved() -> None:
    assert lambda_handler({"order": {"orderId": "1", "simulatePaymentFailure": False}}, None) == {
        "approved": True,
        "status": "PAYMENT_APPROVED",
    }


def test_payment_failed() -> None:
    assert lambda_handler({"order": {"orderId": "1", "simulatePaymentFailure": True}}, None) == {
        "approved": False,
        "status": "PAYMENT_FAILED",
    }
