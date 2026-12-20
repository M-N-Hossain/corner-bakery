from datetime import datetime
from decimal import Decimal

from invoicing import build_invoice
from models import Invoice, Order, OrderItem, Product, Rejection, RunResult
from report import build_report, revenue_per_day, top_products, unique_customers

PRODUCTS = {
    "BREAD-RYE": Product(sku="BREAD-RYE", name="Rye bread", price=Decimal("32.50")),
    "CROISSANT": Product(sku="CROISSANT", name="Croissant", price=Decimal("18.00")),
    "COFFEE": Product(sku="COFFEE", name="Coffee", price=Decimal("29.95")),
}


def make_invoice(
    order_id: int,
    email: str,
    placed_at: str,
    items: tuple[OrderItem, ...],
    discount_percent: int = 0,
) -> Invoice:
    order = Order(
        order_id=order_id,
        email=email,
        placed_at=datetime.fromisoformat(placed_at),
        items=items,
        discount_percent=discount_percent,
    )
    return build_invoice(order, PRODUCTS)


INVOICE_1001 = make_invoice(
    1001,
    "ana@example.com",
    "2026-12-19T08:15:00+01:00",
    (OrderItem("BREAD-RYE", 2), OrderItem("COFFEE", 1)),
    discount_percent=10,
)
INVOICE_1002 = make_invoice(
    1002,
    "bo@example.com",
    "2026-12-19T23:30:00-05:00",
    (OrderItem("CROISSANT", 3), OrderItem("COFFEE", 1)),
)


def test_revenue_uses_copenhagen_day() -> None:
    revenue = revenue_per_day([INVOICE_1001, INVOICE_1002])

    assert {str(day): total for day, total in revenue.items()} == {
        "2026-12-19": Decimal("106.81"),
        "2026-12-20": Decimal("104.94"),
    }


def test_same_customer_with_different_capitals_counts_once() -> None:
    again = make_invoice(
        1003, "Ana@Example.com", "2026-12-19T10:00:00+01:00", (OrderItem("COFFEE", 1),)
    )

    assert unique_customers([INVOICE_1001, INVOICE_1002, again]) == 2


def test_top_products_highest_qty_first_ties_by_sku() -> None:
    assert top_products([INVOICE_1001, INVOICE_1002]) == [
        ("CROISSANT", 3),
        ("BREAD-RYE", 2),
        ("COFFEE", 2),
    ]


def test_full_report() -> None:
    result = RunResult(
        invoices=[INVOICE_1001, INVOICE_1002],
        rejections=[Rejection("1003.json", "item 1: unknown SKU CAKE")],
    )

    assert build_report(result).splitlines() == [
        "Corner Bakery report",
        "",
        "Processed: 2   Rejected: 1   Failed: 0",
        "",
        "Rejected (fix the file and rerun):",
        "  1003.json  item 1: unknown SKU CAKE",
        "",
        "Revenue per day (incl. VAT):",
        "  2026-12-19      106.81",
        "  2026-12-20      104.94",
        "",
        "Unique customers: 2",
        "",
        "Top products by quantity:",
        "  1. CROISSANT  3",
        "  2. BREAD-RYE  2",
        "  3. COFFEE     2",
    ]


def test_empty_report_shows_zeros() -> None:
    report = build_report(RunResult())

    assert "Processed: 0   Rejected: 0   Failed: 0" in report
    assert "Unique customers: 0" in report