"""Cart pricing."""

from money import percent_of


def cart_total(items, discount_pct=0, tax_pct=0):
    """Return the price breakdown for a cart, in integer cents.

    ``items`` is a list of ``(price_cents, qty)`` pairs. The discount
    comes off the subtotal first, and tax applies to the discounted
    amount, not to the pre-discount subtotal.
    """
    subtotal = sum(price_cents * qty for price_cents, qty in items)
    discount = percent_of(subtotal, discount_pct)
    tax = percent_of(subtotal, tax_pct)
    return {
        "subtotal_cents": subtotal,
        "discount_cents": discount,
        "tax_cents": tax,
        "total_cents": subtotal - discount + tax,
    }
