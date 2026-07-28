import logging
import os
from typing import Any

import boto3
from botocore.exceptions import BotoCoreError, ClientError

from shared.datetime_utils import utc_now
from shared.logging_utils import log_event


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, str]:
    order = event.get("order", event)
    order_id = order["orderId"]
    timestamp = utc_now()
    try:
        boto3.resource("dynamodb").Table(os.environ["ORDERS_TABLE_NAME"]).update_item(
            Key={"orderId": order_id},
            UpdateExpression="SET #status = :status, #updatedAt = :timestamp, #history = list_append(if_not_exists(#history, :empty), :history)",
            ExpressionAttributeNames={"#status": "status", "#updatedAt": "updatedAt", "#history": "statusHistory"},
            ExpressionAttributeValues={
                ":status": "PROCESSING_ERROR",
                ":timestamp": timestamp,
                ":empty": [],
                ":history": [{"status": "PROCESSING_ERROR", "timestamp": timestamp}],
            },
            ConditionExpression="attribute_exists(orderId)",
        )
    except (ClientError, BotoCoreError, KeyError) as error:
        log_event(logger, logging.ERROR, "processing_error_update_failed", orderId=order_id, error=type(error).__name__)
        raise
    log_event(logger, logging.ERROR, "processing_error_recorded", orderId=order_id)
    return {"orderId": order_id, "status": "PROCESSING_ERROR"}
