import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from invoicing import build_invoice
from main import invoice_to_dict, write_invoices
from models import Order, OrderItem, Product

PRODUCTS = {
    "BREAD-RYE": Product(sku="BREAD-RYE", name="Rye bread", price=Decimal("32.50")),
    "COFFEE": Product(sku="COFFEE", name="Coffee", price=Decimal("29.95")),
}

ORDER_1001 = Order(
    order_id=1001,
    email="ana@example.com",
    placed_at=datetime.fromisoformat("2026-12-19T08:15:00+01:00"),
    items=(OrderItem("BREAD-RYE", 2), OrderItem("COFFEE", 1)),
    discount_percent=10,
)


def test_money_is_written_as_text() -> None:
    data = invoice_to_dict(build_invoice(ORDER_1001, PRODUCTS))

    assert data["total"] == "106.81"
    assert data["discount"] == "9.50"
    assert data["lines"][0]["unit_price"] == "32.50"
    assert data["placed_at"] == "2026-12-19T08:15:00+01:00"


def test_written_file_is_valid_json(tmp_path: Path) -> None:
    path = tmp_path / "invoices.json"

    write_invoices([build_invoice(ORDER_1001, PRODUCTS)], path)

    data = json.loads(path.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert data[0]["order_id"] == 1001
    assert data[0]["total"] == "106.81"