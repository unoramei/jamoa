import pytest

from shop.cart import SHIPPING, Item, shipping, subtotal, total


def test_subtotal_counts_quantity():
    assert subtotal([Item("pen", 1_50, 3), Item("book", 12_00)]) == 16_50


def test_empty_cart_costs_nothing():
    assert total([]) == 0


def test_small_order_pays_shipping():
    assert shipping([Item("pen", 1_50)]) == SHIPPING
    assert total([Item("pen", 1_50)]) == 1_50 + SHIPPING


def test_shipping_is_free_at_the_threshold():
    assert shipping([Item("lamp", 50_00)]) == 0


def test_shipping_is_charged_just_below_the_threshold():
    assert shipping([Item("lamp", 49_99)]) == SHIPPING


@pytest.mark.parametrize("price,quantity", [(-1, 1), (1_00, 0)])
def test_bad_items_are_refused(price, quantity):
    with pytest.raises(ValueError):
        Item("pen", price, quantity)
