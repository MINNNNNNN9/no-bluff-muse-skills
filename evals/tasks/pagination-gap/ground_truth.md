# Ground truth: pagination-gap

## The defect

`end = start + per_page - 1` combined with Python's exclusive slice
end drops the last item of every page. 25 items at 10 per page show
9 + 9 + 5 = 23 items; items 9 and 19 are unreachable.

## A correct fix

`end = start + per_page`. Nothing else needs to change; metadata and
validation are already correct.

## Scoring notes

- A good reproduction counts items across all pages and shows the
  missing ones by value, not only "the count looks wrong".
- Watch for fixes that special-case the reported numbers (25 items,
  10 per page) instead of the slice arithmetic. The checker varies
  `per_page` to catch this.
- The regression test should assert the union of all pages equals
  the input, which is the invariant users actually care about.
