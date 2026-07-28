import json
import logging
import os
from typing import Any
from uuid import uuid4

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from shared.datetime_utils import utc_now
from shared.decimal_utils import to_dynamodb
from shared.logging_utils import log_event
from shared.response import response


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def parse_body(event: dict[str, Any]) -> dict[str, Any]:
    body = event.get("body")
    if isinstance(body, dict):
        return body
    if not isinstance(body, str) or not body.strip():
        raise ValueError("Request body is required")
    parsed = json.loads(body)
    if not isinstance(parsed, dict):
        raise ValueError("Request body must be a JSON object")
    return parsed


def initial_order(payload: dict[str, Any]) -> dict[str, Any]:
    timestamp = utc_now()
    order_id = str(uuid4())
    return {
        "orderId": order_id,
        "customer": payload.get("customer"),
        "items": payload.get("items"),
        "address": payload.get("address"),
        "paymentMethod": payload.get("paymentMethod"),
        "simulatePaymentFailure": payload.get("simulatePaymentFailure", False),
        "status": "RECEIVED",
        "statusHistory": [{"status": "RECEIVED", "timestamp": timestamp}],
        "createdAt": timestamp,
        "updatedAt": timestamp,
    }


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    try:
        payload = parse_body(event)
    except (ValueError, json.JSONDecodeError) as error:
        return response(400, {"message": str(error)})
    order = initial_order(payload)
    table = boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE_NAME"])
    state_machine = boto3.client("stepfunctions")
    try:
        table.put_item(Item=to_dynamodb(order), ConditionExpression="attribute_not_exists(orderId)")
        execution = state_machine.start_execution(
            stateMachineArn=os.environ["STATE_MACHINE_ARN"],
            name=order["orderId"],
            input=json.dumps(order, ensure_ascii=False),
        )
        table.update_item(
            Key={"orderId": order["orderId"]},
            UpdateExpression="SET executionArn = :execution_arn",
            ExpressionAttributeValues={":execution_arn": execution["executionArn"]},
        )
        log_event(logger, logging.INFO, "order_submitted", orderId=order["orderId"])
        return response(202, {
            "orderId": order["orderId"],
            "status": "RECEIVED",
            "message": "Pedido recebido e enviado para processamento.",
        })
    except (ClientError, BotoCoreError, KeyError) as error:
        log_event(logger, logging.ERROR, "order_submission_failed", orderId=order["orderId"], error=type(error).__name__)
        return response(500, {"message": "Não foi possível processar o pedido."})
