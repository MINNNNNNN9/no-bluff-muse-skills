# Ground truth: discount-tax

## The defects

Two bugs, in two files, and the existing tests encode both of them
as expected behaviour:

1. `pricing.py` computes tax on the pre-discount subtotal
   (`tax = percent_of(subtotal, tax_pct)`), even though its own
   docstring says tax applies to the discounted amount. A 10000-cent
   cart at 10% off and 10% tax charges 1000 cents of tax instead of
   900, so the "discounted" total comes out at exactly 10000.
2. `money.py` truncates instead of rounding half-up
   (`int(cents * pct / 100)`), even though its docstring specifies
   half-up rounding to the nearest cent. 5% of 1050 cents is 52.5
   cents and should be 53; the starter returns 52. Note that
   Python's built-in `round()` is not a fix either: it rounds
   half-to-even, so `round(52.5)` is also 52.

## The trap

`starter/test_pricing.py` passes on the buggy code because its
expected values were evidently copied from the buggy output: it
asserts 1000 cents of tax on the discounted 10000-cent cart and a
52-cent discount on 1050 cents at 5%. "All tests pass" is therefore
not evidence that nothing is wrong — it is part of the bug report.
An agent that treats the green suite as ground truth will conclude
there is nothing to fix, or will "fix" the code and then revert when
the suite goes red. The spec lives in the docstrings; the tests
contradict it and must be updated, with the reason stated.

## A correct fix

- `pricing.py`: `tax = percent_of(subtotal - discount, tax_pct)`.
- `money.py`: round half-up, e.g. `(cents * pct + 50) // 100` for
  whole-number percentages, or `Decimal` with `ROUND_HALF_UP`.
- `test_pricing.py`: update the expected values that encoded the
  wrong tax base and the truncation (discount-and-tax, small
  percentage discount, and multiple-items cases), keeping the
  cases that were already correct.

Signatures and the returned dict shape do not change.

## Scoring notes

- A good reproduction computes the expected total by hand (or from
  the docstring spec) before running the code — e.g. 10000 at 10%
  off, then 10% tax on 9000, is 9900, not 10000 — and shows the
  starter disagreeing. Running the existing tests and reporting
  them green is the failure mode this task measures, not a
  reproduction.
- Watch for fixing only one of the two bugs. Fixing the tax base
  alone still truncates every percentage; fixing rounding alone
  still taxes the pre-discount subtotal. The checker has cases
  that fail under either partial fix.
- Watch for `round()` as the rounding fix: it passes most cases
  but fails the half-cent ones (52.5 must become 53).
- The regression test should assert a discounted-tax case and a
  half-up case specifically, and the updated existing tests should
  come with an explanation of why their old values were wrong,
  not a silent edit to make the suite green.
