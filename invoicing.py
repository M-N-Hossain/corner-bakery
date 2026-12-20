"""Money maths: turns a checked Order into an Invoice. No files, no printing."""

from decimal import ROUND_HALF_UP, Decimal

from models import Invoice, InvoiceLine, Order, Product

CENT = Decimal("0.01")
VAT_RATE = Decimal("0.25")


def round_money(amount: Decimal) -> Decimal:
    """Round to whole øre (0.01), halves go up."""
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def build_invoice(order: Order, products: dict[str, Product]) -> Invoice:
    """Calculate an invoice. Assumes parse_order already checked the order."""
    invoice_lines: list[InvoiceLine] = []
    for order_line in order.lines:
        product = products[order_line.sku]
        line_total = round_money(product.price * order_line.qty)
        invoice_lines.append(
            InvoiceLine(
                sku=order_line.sku,
                name=product.name,
                qty=order_line.qty,
                unit_price=product.price,
                line_total=line_total,
            )
        )

    subtotal = sum((line.line_total for line in invoice_lines), Decimal("0.00"))
    discount = round_money(subtotal * order.discount_percent / 100)
    after_discount = subtotal - discount
    vat = round_money(after_discount * VAT_RATE)
    total = after_discount + vat

    return Invoice(
        order_id=order.order_id,
        email=order.email,
        placed_at=order.placed_at,
        lines=tuple(invoice_lines),
        subtotal=subtotal,
        discount=discount,
        vat=vat,
        total=total,
    )