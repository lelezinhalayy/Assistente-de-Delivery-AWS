import logging
import os
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from shared.logging_utils import log_event
from shared.response import response


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    order_id = (event.get("pathParameters") or {}).get("orderId")
    if not order_id:
        return response(400, {"message": "orderId é obrigatório."})
    try:
        result = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE_NAME"]).get_item(Key={"orderId": order_id})
    except (ClientError, BotoCoreError, KeyError) as error:
        log_event(logger, logging.ERROR, "order_lookup_failed", orderId=order_id, error=type(error).__name__)
        return response(500, {"message": "Não foi possível consultar o pedido."})
    item = result.get("Item")
    if not item:
        return response(404, {"message": "Pedido não encontrado."})
    return response(200, item)
