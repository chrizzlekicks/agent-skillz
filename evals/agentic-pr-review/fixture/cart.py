"""Small shopping cart with prices expressed in cents."""

FREE_SHIPPING_CENTS = 5000
SHIPPING_CENTS = 500


def subtotal(items):
    return sum(price * quantity for price, quantity in items)


def shipping(items):
    if subtotal(items) >= FREE_SHIPPING_CENTS:
        return 0
    return SHIPPING_CENTS


def total(items):
    return subtotal(items) + shipping(items)


def qualifies_for_free_shipping(items):
    return subtotal(items) >= FREE_SHIPPING_CENTS
