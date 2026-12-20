import json
from decimal import Decimal
from pathlib import Path

from main import run
from models import Rejection

PRODUCTS = {
    "BREAD-RYE": {"name": "Rye bread", "price": "32.50"},
    "CROISSANT": {"name": "Croissant", "price": "18.00"},
    "COFFEE": {"name": "Coffee", "price": "29.95"},
}

ORDER_1001 = {
    "order_id": 1001,
    "email": "ana@example.com",
    "placed_at": "2026-12-19T08:15:00+01:00",
    "items": [{"sku": "BREAD-RYE", "qty": 2}, {"sku": "COFFEE", "qty": 1}],
    "discount_percent": 10,
}

ORDER_1002 = {
    "order_id": 1002,
    "email": "bo@example.com",
    "placed_at": "2026-12-19T23:30:00-05:00",
    "items": [{"sku": "CROISSANT", "qty": 3}, {"sku": "COFFEE", "qty": 1}],
}


def make_folder(tmp_path: Path, files: dict[str, str]) -> tuple[Path, Path]:
    """Write products.json and order files into a fresh test folder."""
    products_path = tmp_path / "products.json"
    products_path.write_text(json.dumps(PRODUCTS), encoding="utf-8")
    orders_dir = tmp_path / "orders"
    orders_dir.mkdir()
    for name, text in files.items():
        (orders_dir / name).write_text(text, encoding="utf-8")
    return orders_dir, products_path


def test_full_run(tmp_path: Path) -> None:
    unknown_sku = dict(ORDER_1001)
    unknown_sku["order_id"] = 1004
    unknown_sku["items"] = [{"sku": "CAKE", "qty": 1}]
    orders_dir, products_path = make_folder(
        tmp_path,
        {
            "1001.json": json.dumps(ORDER_1001),
            "1002.json": json.dumps(ORDER_1002),
            "1003.json": '{"order_id": 1003,',
            "1004.json": json.dumps(unknown_sku),
            "notes.txt": "not an order",
        },
    )

    result = run(orders_dir, products_path)

    assert [invoice.total for invoice in result.invoices] == [
        Decimal("106.81"),
        Decimal("104.94"),
    ]
    assert result.rejections == [
        Rejection("1003.json", "invalid JSON"),
        Rejection("1004.json", "item 1: unknown SKU CAKE"),
    ]
    assert result.failures == []


def test_empty_folder(tmp_path: Path) -> None:
    orders_dir, products_path = make_folder(tmp_path, {})

    result = run(orders_dir, products_path)

    assert result.invoices == []
    assert result.rejections == []
    assert result.failures == []


def test_duplicate_order_id_first_file_wins(tmp_path: Path) -> None:
    orders_dir, products_path = make_folder(
        tmp_path,
        {
            "a_1001.json": json.dumps(ORDER_1001),
            "b_1001.json": json.dumps(ORDER_1001),
        },
    )

    result = run(orders_dir, products_path)

    assert len(result.invoices) == 1
    assert result.rejections == [Rejection("b_1001.json", "duplicate order_id 1001")]


def test_decimal_discount_in_file_is_rejected(tmp_path: Path) -> None:
    text = json.dumps(ORDER_1001).replace(
        '"discount_percent": 10', '"discount_percent": 10.5'
    )
    orders_dir, products_path = make_folder(tmp_path, {"1001.json": text})

    result = run(orders_dir, products_path)

    assert result.rejections == [
        Rejection("1001.json", "discount_percent must be a whole number")
    ]