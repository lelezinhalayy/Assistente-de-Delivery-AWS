import json
import logging
import os
from decimal import Decimal
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from shared.decimal_utils import calculate_total
from shared.logging_utils import log_event


logger = logging.getLogger()
logger.setLevel(logging.INFO)
FALLBACK_RESPONSE = {
    "customerMessage": "Seu pedido foi aprovado e está sendo preparado.",
    "orderSummary": "Pedido confirmado com sucesso.",
}


def format_brl(amount: Decimal) -> str:
    return f"R$ {amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def model_prompt(order: dict[str, Any], status: str) -> str:
    customer = order.get("customer") or {}
    items = order.get("items") or []
    total = calculate_total(items)
    data = {
        "nomeCliente": customer.get("name", ""),
        "preferencias": customer.get("preferences", ""),
        "itens": [{"nome": item.get("name", ""), "quantidade": item.get("quantity", 0)} for item in items],
        "valorTotal": format_brl(total),
        "status": status,
    }
    return (
        "Responda apenas com um objeto JSON válido com as chaves customerMessage e orderSummary. "
        "Escreva em português do Brasil. customerMessage deve ter no máximo três frases. "
        "Não invente itens, valores, prazos ou informações e use somente os dados fornecidos. "
        f"Dados: {json.dumps(data, ensure_ascii=False)}"
    )


def parse_model_response(text: str) -> dict[str, str]:
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("Model response must be an object")
    message = parsed.get("customerMessage")
    summary = parsed.get("orderSummary")
    if not isinstance(message, str) or not message.strip() or not isinstance(summary, str) or not summary.strip():
        raise ValueError("Model response is missing required strings")
    if len([part for part in message.replace("!", ".").replace("?", ".").split(".") if part.strip()]) > 3:
        raise ValueError("Customer message has too many sentences")
    return {"customerMessage": message.strip(), "orderSummary": summary.strip()}


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, str]:
    order = event.get("order", event)
    status = event.get("status", "PAYMENT_APPROVED")
    try:
        model_id = os.environ["BEDROCK_MODEL_ID"]
        if not model_id:
            raise ValueError("BEDROCK_MODEL_ID is required")
        client = boto3.client("bedrock-runtime", region_name=os.environ.get("AWS_REGION"))
        result = client.converse(
            modelId=model_id,
            messages=[{"role": "user", "content": [{"text": model_prompt(order, status)}]}],
            inferenceConfig={"maxTokens": 300, "temperature": 0.2},
        )
        text = result["output"]["message"]["content"][0]["text"]
        response = parse_model_response(text)
        log_event(logger, logging.INFO, "order_personalized", orderId=order.get("orderId"))
        return response
    except (ClientError, BotoCoreError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        log_event(logger, logging.WARNING, "order_personalization_fallback", orderId=order.get("orderId") if isinstance(order, dict) else None, error=type(error).__name__)
        return FALLBACK_RESPONSE
