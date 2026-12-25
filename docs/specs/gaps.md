# Spec: gaps around a window, and its free block

A Slot has `cells` time cells, numbered 0 to cells - 1 (cell 0 is the
earliest). Each cell is free or busy. Create one with `Slot(cells)` and
book cells with `slot.book(start, end)` (both inclusive).

A window is the cells `start` to `end`, both inclusive.

## Function
### slot.gaps(start, end)
For a free window, returns a tuple of three integers
`(gap_before, gap_after, block)`:

- `gap_before`: the number of free cells right before the window, up to
  the nearest busy cell or the start of the slot.
- `gap_after`: the number of free cells right after the window, up to the
  nearest busy cell or the end of the slot.
- `block`: the size of the whole run of free cells that contains the
  window, so `block = gap_before + (end - start + 1) + gap_after`.

Equivalently, with `before` = the nearest busy cell before `start` (or -1
if there is none) and `after` = the nearest busy cell after `end` (or
`cells` if there is none):

- gap_before = start - before - 1
- gap_after = after - end - 1
- block = after - before - 1

## Rules
- The window must be valid: 0 <= start <= end < cells. Otherwise it
  raises `ValueError("invalid time range")`.
- The window must be free (no busy cell from start to end). Otherwise it
  raises `ValueError("window not free")`.
- An invalid window raises "invalid time range", even if it is also busy.
- It does not change the slot.
- Gaps are counted on the whole slot, not cut to any other window.

## Examples
Slot(8) with cells 2 and 5 busy (book(2, 2), book(5, 5)):

| window | gap_before | gap_after | block |
|---|---|---|---|
| (3, 4) | 0 | 0 | 2 |
| (0, 0) | 0 | 1 | 2 |
| (1, 1) | 1 | 0 | 2 |
| (6, 6) | 0 | 1 | 2 |
| (6, 7) | 0 | 0 | 2 |

More cases:

- Empty Slot(8), window (2, 4): (2, 3, 8).
- Empty Slot(8), window (0, 7): (0, 0, 8).
- Slot(8) with cells 2 and 5 busy, window (1, 3) or (2, 2):
  ValueError("window not free").
- Slot(8), window (5, 3), (-1, 0) or (7, 8): ValueError("invalid time range").
