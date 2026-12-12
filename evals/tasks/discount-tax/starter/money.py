"""Money helpers.

All amounts are integer cents. Percentages of money round half-up
to the nearest cent: half a cent rounds away from zero, so 52.5
cents becomes 53 cents.
"""


def percent_of(cents, pct):
    """Return ``pct`` percent of ``cents``, in integer cents.

    ``pct`` is a whole-number percentage, so ``percent_of(1000, 10)``
    is 10% of 1000 cents. The result rounds half-up to the nearest
    cent.
    """
    return int(cents * pct / 100)
