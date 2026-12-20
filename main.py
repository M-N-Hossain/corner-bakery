"""Runs the whole pipeline: read, check, invoice. Piece 6 adds writing and printing."""

import json
import traceback
from decimal import Decimal
from pathlib import Path

from input_reader import list_order_files, read_products
from invoicing import build_invoice
from models import OrderError, Rejection, RunResult
from parsing import parse_order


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