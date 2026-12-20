from datetime import datetime
from decimal import Decimal

from invoicing import build_invoice, round_money
from models import Order, OrderItem, Product

PRODUCTS = {
    "BREAD-RYE": Product(sku="BREAD-RYE", name="Rye bread", price=Decimal("32.50")),
    "CROISSANT": Product(sku="CROISSANT", name="Croissant", price=Decimal("18.00")),
    "COFFEE": Product(sku="COFFEE", name="Coffee", price=Decimal("29.95")),
}


def make_order(
    items: tuple[OrderItem, ...], discount_percent: int = 0, order_id: int = 1001
) -> Order:
    return Order(
        order_id=order_id,
        email="ana@example.com",
        placed_at=datetime.fromisoformat("2026-12-19T08:15:00+01:00"),
        items=items,
        discount_percent=discount_percent,
    )


def test_round_money_rounds_half_up() -> None:
    assert round_money(Decimal("9.495")) == Decimal("9.50")
    assert round_money(Decimal("21.3625")) == Decimal("21.36")
    assert round_money(Decimal("0.005")) == Decimal("0.01")


def test_order_1001_with_discount() -> None:
    order = make_order(
        items=(OrderItem("BREAD-RYE", 2), OrderItem("COFFEE", 1)),
        discount_percent=10,
    )

    invoice = build_invoice(order, PRODUCTS)

    assert invoice.subtotal == Decimal("94.95")
    assert invoice.discount == Decimal("9.50")
    assert invoice.vat == Decimal("21.36")
    assert invoice.total == Decimal("106.81")


def test_order_1002_without_discount() -> None:
    order = make_order(
        items=(OrderItem("CROISSANT", 3), OrderItem("COFFEE", 1)),
        order_id=1002,
    )

    invoice = build_invoice(order, PRODUCTS)

    assert invoice.discount == Decimal("0.00")
    assert invoice.vat == Decimal("20.99")
    assert invoice.total == Decimal("104.94")


def test_invoice_adds_up_on_paper() -> None:
    order = make_order(
        items=(OrderItem("BREAD-RYE", 2), OrderItem("COFFEE", 1)),
        discount_percent=10,
    )

    invoice = build_invoice(order, PRODUCTS)

    line_sum = sum(line.line_total for line in invoice.lines)
    assert line_sum == invoice.subtotal
    assert invoice.subtotal - invoice.discount + invoice.vat == invoice.total