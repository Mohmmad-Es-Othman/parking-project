# Spec: nearest busy cell

A Slot has `cells` time cells, numbered 0 to cells - 1 (cell 0 is the
earliest). Each cell is free or busy. Create one with `Slot(cells)` and
book cells with `slot.book(start, end)` (both inclusive).

## Functions
### slot.nearest_busy_before(t)
Returns the index of the busy cell with the largest index **smaller than t**.
If no busy cell has an index smaller than t, returns -1.

### slot.nearest_busy_after(t)
Returns the index of the busy cell with the smallest index **greater than t**.
If no busy cell has an index greater than t, returns `cells`.

## Rules for both
- Cell t itself is never returned, even if it is busy.
- They return an index, not a distance.
- They do not change the slot.
- t must satisfy 0 <= t < cells. Otherwise they raise
  `ValueError("invalid time range")`.

## Examples
Slot(8) with cells 2 and 5 busy (book(2, 2), book(5, 5)):

| t | nearest_busy_before(t) | nearest_busy_after(t) |
|---|---|---|
| 0 | -1 | 2 |
| 2 | -1 | 5 |
| 3 | 2 | 5 |
| 5 | 2 | 8 |
| 7 | 5 | 8 |

More cases:

- Empty Slot(8): before(t) = -1 and after(t) = 8 for every t.
- t = -1 or t = 8 on Slot(8): ValueError("invalid time range").
