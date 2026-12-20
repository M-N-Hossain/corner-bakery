"""Runs the whole pipeline: read, check, invoice, write invoices.json, print report."""

import json
import sys
import traceback
from decimal import Decimal
from pathlib import Path

from input_reader import list_order_files, read_products
from invoicing import build_invoice
from models import Invoice, OrderError, Rejection, RunResult
from parsing import parse_order
from report import build_report

PRODUCTS_PATH = Path("products.json")
ORDERS_DIR = Path("orders")
INVOICES_PATH = Path("invoices.json")


def run(orders_dir: Path, products_path: Path) -> RunResult:
    """Process every order file. One bad file never stops the run."""
    products = read_products(products_path)
    result = RunResult()
    seen_ids: set[int] = set()

    for path in list_order_files(orders_dir):
        try:
            text = path.read_text(encoding="utf-8")
            data = json.loads(text, parse_float=Decimal)
            order = parse_order(data, products)
            if order.order_id in seen_ids:
                raise OrderError(f"duplicate order_id {order.order_id}")
            seen_ids.add(order.order_id)
            result.invoices.append(build_invoice(order, products))
        except (json.JSONDecodeError, UnicodeDecodeError):
            result.rejections.append(Rejection(path.name, "invalid JSON"))
        except OrderError as error:
            result.rejections.append(Rejection(path.name, str(error)))
        except Exception:  # noqa: BLE001 - deliberate: our bug, made loud below
            traceback.print_exc()
            result.failures.append(
                Rejection(path.name, "internal error, contact the developer")
            )

    return result


def invoice_to_dict(invoice: Invoice) -> dict:
    """Turn an Invoice into plain JSON-ready data. Money as text, never float."""
    return {
        "order_id": invoice.order_id,
        "email": invoice.email,
        "placed_at": invoice.placed_at.isoformat(),
        "lines": [
            {
                "sku": line.sku,
                "name": line.name,
                "qty": line.qty,
                "unit_price": str(line.unit_price),
                "line_total": str(line.line_total),
            }
            for line in invoice.lines
        ],
        "subtotal": str(invoice.subtotal),
        "discount": str(invoice.discount),
        "vat": str(invoice.vat),
        "total": str(invoice.total),
    }


def write_invoices(invoices: list[Invoice], path: Path) -> None:
    data = [invoice_to_dict(invoice) for invoice in invoices]
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    result = run(ORDERS_DIR, PRODUCTS_PATH)
    write_invoices(result.invoices, INVOICES_PATH)
    print(build_report(result))
    if result.failures:
        sys.exit(1)


if __name__ == "__main__":
    main()