"""Reads the input files. The only file (besides main.py) that touches the disk."""

import json
from decimal import Decimal
from pathlib import Path

from models import Product


def read_products(path: Path) -> dict[str, Product]:
    """Read products.json into {sku: Product}. A broken price list stops the run."""
    data = json.loads(path.read_text(encoding="utf-8"))
    products: dict[str, Product] = {}
    for sku, info in data.items():
        products[sku] = Product(sku=sku, name=info["name"], price=Decimal(info["price"]))
    return products


def list_order_files(folder: Path) -> list[Path]:
    """All .json files in the folder, sorted by file name."""
    return sorted(folder.glob("*.json"))