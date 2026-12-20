"""Checks an order from a file and turns it into an Order.

Raises OrderError with a reason the owner can read.
"""

from datetime import datetime

from models import Order, OrderError, OrderItem, Product

REQUIRED_FIELDS = ("order_id", "email", "placed_at", "items")


def is_whole_number(value: object) -> bool:
    """True for ints like 0 or 7. False for bools, Decimals, floats and text."""
    return isinstance(value, int) and not isinstance(value, bool)


def parse_placed_at(text: object) -> datetime:
    if not isinstance(text, str):
        raise OrderError("placed_at must be text")
    try:
        placed_at = datetime.fromisoformat(text)
    except ValueError:
        raise OrderError(f"placed_at is not a valid date: {text}")
    if placed_at.tzinfo is None:
        raise OrderError("placed_at has no time zone")
    return placed_at


def parse_item(
    item: object, item_number: int, products: dict[str, Product]
) -> OrderItem:
    """Check one entry of the items list."""
    if not isinstance(item, dict):
        raise OrderError(f"item {item_number} must be an object")
    sku = item.get("sku")
    qty = item.get("qty")
    if not isinstance(sku, str):
        raise OrderError(f"item {item_number}: sku must be text")
    if sku not in products:
        raise OrderError(f"item {item_number}: unknown SKU {sku}")
    if not is_whole_number(qty) or qty <= 0:
        raise OrderError(f"item {item_number}: qty must be a whole number above 0")
    return OrderItem(sku=sku, qty=qty)


def parse_items(items: object, products: dict[str, Product]) -> tuple[OrderItem, ...]:
    """Check the whole items list. One bad item rejects the order."""
    if not isinstance(items, list):
        raise OrderError("items must be a list")
    if not items:
        raise OrderError("order has no items")

    checked_items: list[OrderItem] = []
    item_number = 1
    for item in items:
        checked_items.append(parse_item(item, item_number, products))
        item_number += 1
    return tuple(checked_items)


def parse_discount(discount: object) -> int:
    if not is_whole_number(discount):
        raise OrderError("discount_percent must be a whole number")
    if not 0 <= discount <= 100:
        raise OrderError("discount_percent must be 0 to 100")
    return discount


def parse_order(data: object, products: dict[str, Product]) -> Order:
    """Check every rule for one order. Return an Order, or raise OrderError."""
    if not isinstance(data, dict):
        raise OrderError("order must be a JSON object")
    for field in REQUIRED_FIELDS:
        if field not in data:
            raise OrderError(f"missing field: {field}")

    order_id = data["order_id"]
    if not is_whole_number(order_id) or order_id <= 0:
        raise OrderError("order_id must be a whole number above 0")

    email = data["email"]
    if not isinstance(email, str) or "@" not in email:
        raise OrderError("email must contain @")

    placed_at = parse_placed_at(data["placed_at"])
    items = parse_items(data["items"], products)
    discount_percent = parse_discount(data.get("discount_percent", 0))

    return Order(
        order_id=order_id,
        email=email,
        placed_at=placed_at,
        items=items,
        discount_percent=discount_percent,
    )