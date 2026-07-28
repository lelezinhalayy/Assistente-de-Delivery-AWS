import json

from botocore.exceptions import ClientError

from personalize_order import app


class ConverseClient:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def converse(self, **kwargs):
        if self.error:
            raise self.error
        return self.result


def event() -> dict:
    return {
        "order": {
            "orderId": "order-1",
            "customer": {"name": "Willie", "preferences": "Objetivo"},
            "items": [{"name": "Hambúrguer", "quantity": 2, "unitPrice": 25.9}],
        },
        "status": "PAYMENT_APPROVED",
    }


def test_valid_bedrock_response(monkeypatch) -> None:
    monkeypatch.setenv("BEDROCK_MODEL_ID", "test-model")
    client = ConverseClient({"output": {"message": {"content": [{"text": json.dumps({"customerMessage": "Willie, pedido aprovado.", "orderSummary": "2 hambúrgueres."})}]}}})
    monkeypatch.setattr(app.boto3, "client", lambda *args, **kwargs: client)
    assert app.lambda_handler(event(), None) == {"customerMessage": "Willie, pedido aprovado.", "orderSummary": "2 hambúrgueres."}


def test_invalid_bedrock_response_uses_fallback(monkeypatch) -> None:
    monkeypatch.setenv("BEDROCK_MODEL_ID", "test-model")
    client = ConverseClient({"output": {"message": {"content": [{"text": "not-json"}]}}})
    monkeypatch.setattr(app.boto3, "client", lambda *args, **kwargs: client)
    assert app.lambda_handler(event(), None) == app.FALLBACK_RESPONSE


def test_bedrock_exception_uses_fallback(monkeypatch) -> None:
    monkeypatch.setenv("BEDROCK_MODEL_ID", "test-model")
    error = ClientError({"Error": {"Code": "AccessDeniedException", "Message": "Denied"}}, "Converse")
    monkeypatch.setattr(app.boto3, "client", lambda *args, **kwargs: ConverseClient(error=error))
    assert app.lambda_handler(event(), None) == app.FALLBACK_RESPONSE
