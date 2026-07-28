import json
from typing import Any

from shared.decimal_utils import to_json


def response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json; charset=utf-8"},
        "body": json.dumps(to_json(body), ensure_ascii=False),
    }
