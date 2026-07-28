from decimal import Decimal

from shared.decimal_utils import to_json


def test_decimal_conversion_for_json() -> None:
    assert to_json({"total": Decimal("59.80"), "quantity": Decimal("2")}) == {"total": 59.8, "quantity": 2}
