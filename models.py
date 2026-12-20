"""Data shapes for the Corner Bakery invoice script. No logic here."""

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price: Decimal  # excluding VAT


@dataclass(frozen=True)
class OrderItem:
    sku: str
    qty: int


@dataclass(frozen=True)
class Order:
    order_id: int
    email: str
    placed_at: datetime  # always aware (has an offset)
    items: tuple[OrderItem, ...]
    discount_percent: int  # 0 if the field was missing


@dataclass(frozen=True)
class InvoiceLine:
    sku: str
    name: str
    qty: int
    unit_price: Decimal
    line_total: Decimal


@dataclass(frozen=True)
class Invoice:
    order_id: int
    email: str
    placed_at: datetime
    lines: tuple[InvoiceLine, ...]
    subtotal: Decimal
    discount: Decimal
    vat: Decimal
    total: Decimal


@dataclass(frozen=True)
class Rejection:
    source: str  # file name, e.g. "1003.json"
    reason: str


class OrderError(Exception):
    """Raised when an order breaks a rule. The message is the reason."""


@dataclass
class RunResult:
    """Everything one run produced. Filled in while the run goes through files."""

    invoices: list[Invoice] = field(default_factory=list)
    rejections: list[Rejection] = field(default_factory=list)  # bad data: owner fixes
    failures: list[Rejection] = field(default_factory=list)  # our bug: developer fixes