"""What an order costs. Money is always a whole number of cents, never a float."""

from dataclasses import dataclass

FREE_SHIPPING_FROM = 50_00
SHIPPING = 4_99


@dataclass(frozen=True)
class Item:
    name: str
    price_cents: int
    quantity: int = 1

    def __post_init__(self):
        if self.price_cents < 0 or self.quantity < 1:
            raise ValueError(f"bad item: {self.name!r}")


def subtotal(items):
    return sum(item.price_cents * item.quantity for item in items)


def shipping(items):
    """Free for an empty cart and from FREE_SHIPPING_FROM up, a flat fee below it."""
    amount = subtotal(items)
    return 0 if amount == 0 or amount >= FREE_SHIPPING_FROM else SHIPPING


def total(items):
    return subtotal(items) + shipping(items)
