from decimal import Decimal

import pytest

from models import OrderError, Product
from parsing import parse_order

PRODUCTS = {
    "BREAD-RYE": Product(sku="BREAD-RYE", name="Rye bread", price=Decimal("32.50")),
    "COFFEE": Product(sku="COFFEE", name="Coffee", price=Decimal("29.95")),
}


def valid_data() -> dict:
    """A fresh, valid order dict. Each test changes one thing."""
    return {
        "order_id": 1001,
        "email": "ana@example.com",
        "placed_at": "2026-12-19T08:15:00+01:00",
        "items": [
            {"sku": "BREAD-RYE", "qty": 2},
            {"sku": "COFFEE", "qty": 1},
        ],
        "discount_percent": 10,
    }


def rejection_reason(data: object) -> str:
    """Run parse_order, expect OrderError, and return its message."""
    with pytest.raises(OrderError) as error_info:
        parse_order(data, PRODUCTS)
    return str(error_info.value)


# --- valid orders ---


def test_valid_order_is_parsed() -> None:
    order = parse_order(valid_data(), PRODUCTS)

    assert order.order_id == 1001
    assert order.placed_at.utcoffset() is not None
    assert len(order.items) == 2
    assert order.items[0].sku == "BREAD-RYE"
    assert order.discount_percent == 10


def test_missing_discount_means_zero() -> None:
    data = valid_data()
    del data["discount_percent"]

    assert parse_order(data, PRODUCTS).discount_percent == 0


def test_same_sku_twice_gives_two_items() -> None:
    data = valid_data()
    data["items"] = [{"sku": "COFFEE", "qty": 1}, {"sku": "COFFEE", "qty": 2}]

    assert len(parse_order(data, PRODUCTS).items) == 2


# --- rejections: one rule per test ---


def test_rejects_non_object() -> None:
    assert rejection_reason([1, 2]) == "order must be a JSON object"


def test_rejects_missing_email() -> None:
    data = valid_data()
    del data["email"]
    assert rejection_reason(data) == "missing field: email"


def test_rejects_email_without_at() -> None:
    data = valid_data()
    data["email"] = "ana.example.com"
    assert rejection_reason(data) == "email must contain @"


def test_rejects_unknown_sku() -> None:
    data = valid_data()
    data["items"][1]["sku"] = "CAKE"
    assert rejection_reason(data) == "item 2: unknown SKU CAKE"


def test_rejects_qty_zero() -> None:
    data = valid_data()
    data["items"][0]["qty"] = 0
    assert rejection_reason(data) == "item 1: qty must be a whole number above 0"


def test_rejects_qty_as_text() -> None:
    data = valid_data()
    data["items"][0]["qty"] = "2"
    assert rejection_reason(data) == "item 1: qty must be a whole number above 0"


def test_rejects_qty_with_decimals() -> None:
    data = valid_data()
    data["items"][0]["qty"] = Decimal("2.5")
    assert rejection_reason(data) == "item 1: qty must be a whole number above 0"


def test_rejects_qty_true() -> None:
    data = valid_data()
    data["items"][0]["qty"] = True
    assert rejection_reason(data) == "item 1: qty must be a whole number above 0"


def test_rejects_empty_items() -> None:
    data = valid_data()
    data["items"] = []
    assert rejection_reason(data) == "order has no items"


def test_rejects_naive_timestamp() -> None:
    data = valid_data()
    data["placed_at"] = "2026-12-19T08:15:00"
    assert rejection_reason(data) == "placed_at has no time zone"


def test_rejects_unreadable_timestamp() -> None:
    data = valid_data()
    data["placed_at"] = "yesterday"
    assert rejection_reason(data) == "placed_at is not a valid date: yesterday"


def test_rejects_discount_above_100() -> None:
    data = valid_data()
    data["discount_percent"] = 150
    assert rejection_reason(data) == "discount_percent must be 0 to 100"


def test_rejects_negative_discount() -> None:
    data = valid_data()
    data["discount_percent"] = -5
    assert rejection_reason(data) == "discount_percent must be 0 to 100"


def test_rejects_discount_with_decimals() -> None:
    data = valid_data()
    data["discount_percent"] = Decimal("10.5")
    assert rejection_reason(data) == "discount_percent must be a whole number"