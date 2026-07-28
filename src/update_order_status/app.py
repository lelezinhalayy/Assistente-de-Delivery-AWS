import logging
import os
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from shared.datetime_utils import utc_now
from shared.decimal_utils import to_dynamodb
from shared.logging_utils import log_event


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, str]:
    order = event.get("order", event)
    order_id = order["orderId"]
    status = event["status"]
    timestamp = utc_now()
    names = {"#status": "status", "#updatedAt": "updatedAt", "#history": "statusHistory"}
    values: dict[str, Any] = {
        ":status": status,
        ":timestamp": timestamp,
        ":empty_history": [],
        ":history": [{"status": status, "timestamp": timestamp}],
    }
    assignments = [
        "#status = :status",
        "#updatedAt = :timestamp",
        "#history = list_append(if_not_exists(#history, :empty_history), :history)",
    ]
    for event_key, field in (("customerMessage", "customerMessage"), ("orderSummary", "orderSummary"), ("total", "total")):
        if event.get(event_key):
            name_key = f"#{field}"
            value_key = f":{field}"
            names[name_key] = field
            values[value_key] = to_dynamodb(event[event_key])
            assignments.append(f"{name_key} = {value_key}")
    try:
        boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE_NAME"]).update_item(
            Key={"orderId": order_id},
            UpdateExpression="SET " + ", ".join(assignments),
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=values,
            ConditionExpression="attribute_exists(orderId)",
        )
    except (ClientError, BotoCoreError, KeyError) as error:
        log_event(logger, logging.ERROR, "order_status_update_failed", orderId=order_id, status=status, error=type(error).__name__)
        raise
    log_event(logger, logging.INFO, "order_status_updated", orderId=order_id, status=status)
    return {"orderId": order_id, "status": status}
