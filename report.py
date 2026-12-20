"""Builds the owner's evening report as text. No files, no printing."""

from datetime import date
from decimal import Decimal
from zoneinfo import ZoneInfo

from models import Invoice, Rejection, RunResult

COPENHAGEN = ZoneInfo("Europe/Copenhagen")


def revenue_per_day(invoices: list[Invoice]) -> dict[date, Decimal]:
    """Total incl. VAT per Copenhagen calendar day, oldest day first."""
    totals: dict[date, Decimal] = {}
    for invoice in invoices:
        day = invoice.placed_at.astimezone(COPENHAGEN).date()
        totals[day] = totals.get(day, Decimal("0.00")) + invoice.total
    return dict(sorted(totals.items()))


def unique_customers(invoices: list[Invoice]) -> int:
    """Count distinct emails. Ana@Example.com and ana@example.com are one customer."""
    emails = {invoice.email.strip().lower() for invoice in invoices}
    return len(emails)


def most_sold_first(sku_and_qty: tuple[str, int]) -> tuple[int, str]:
    """Sort key: highest qty first; on a tie, sku in A to Z order."""
    sku, qty = sku_and_qty
    return (-qty, sku)


def top_products(invoices: list[Invoice], limit: int = 3) -> list[tuple[str, int]]:
    """The products sold most, by quantity."""
    qty_per_sku: dict[str, int] = {}
    for invoice in invoices:
        for line in invoice.lines:
            qty_per_sku[line.sku] = qty_per_sku.get(line.sku, 0) + line.qty
    ranked = sorted(qty_per_sku.items(), key=most_sold_first)
    return ranked[:limit]


def format_rejections(title: str, rejections: list[Rejection]) -> list[str]:
    if not rejections:
        return []
    lines = ["", title]
    for rejection in rejections:
        lines.append(f"  {rejection.source}  {rejection.reason}")
    return lines


def build_report(result: RunResult) -> str:
    """The full evening report for the owner."""
    processed = len(result.invoices)
    rejected = len(result.rejections)
    failed = len(result.failures)
    lines = [
        "Corner Bakery report",
        "",
        f"Processed: {processed}   Rejected: {rejected}   Failed: {failed}",
    ]
    lines += format_rejections("Rejected (fix the file and rerun):", result.rejections)
    lines += format_rejections(
        "Failed (program error, contact the developer):", result.failures
    )

    lines += ["", "Revenue per day (incl. VAT):"]
    revenue = revenue_per_day(result.invoices)
    if not revenue:
        lines.append("  none")
    for day, total in revenue.items():
        lines.append(f"  {day.isoformat()}  {total:>10}")

    lines += ["", f"Unique customers: {unique_customers(result.invoices)}"]

    lines += ["", "Top products by quantity:"]
    top = top_products(result.invoices)
    if not top:
        lines.append("  none")
    position = 1
    for sku, qty in top:
        lines.append(f"  {position}. {sku:<10} {qty}")
        position += 1

    return "\n".join(lines)