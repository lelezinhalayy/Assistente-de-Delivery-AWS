from decimal import Decimal, InvalidOperation
from typing import Any


def as_decimal(value: Any) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("Boolean values are not valid monetary values")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise ValueError("Invalid decimal value") from error
    if not result.is_finite():
        raise ValueError("Decimal value must be finite")
    return result


def to_dynamodb(value: Any) -> Any:
    if isinstance(value, float):
        return as_decimal(value)
    if isinstance(value, Decimal):
        return value
    if isinstance(value, dict):
        return {key: to_dynamodb(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_dynamodb(item) for item in value]
    return value


def to_json(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, dict):
        return {key: to_json(item) for key, item in value.items()}
    if isinstance(value, list):
        return [to_json(item) for item in value]
    return value


def calculate_total(items: list[dict[str, Any]]) -> Decimal:
    total = Decimal("0")
    for item in items:
        total += as_decimal(item["quantity"]) * as_decimal(item["unitPrice"])
    return total.quantize(Decimal("0.01"))
