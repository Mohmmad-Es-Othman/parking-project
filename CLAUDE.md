# Parking slot allocation: handoff from a claude.ai chat

## Goal
Choose the best slot(s) for each parking reservation. We are now rebuilding the
code step by step, together, and the user is learning QA along the way.

## How to work with the user
- Reply in Arabic (Levantine dialect is fine). Words inside images: English only.
- Do only what is asked. Do not change other code or add extra deliverables.
- Small steps. Name each test technique by its scientific name.
- Justify numbers exactly; he checks them.

## Model
- Garage = N slots. Slot = one integer bitmask, bit i = time cell i, 1 = busy.
- Request = contiguous window [start..end], inclusive. A booking may switch slots.

## Cost of a path (lower is better)
Cost = w_sw * switches + dPP - w_R * FullBlockSize
- PP = sum(K / s) over free pieces of size s, K = 60, on the FULL slot.
- dPP = PP(after) - PP(before). Per slot visit:
  K/gap_before + K/gap_after - K/block (a zero gap adds nothing).
- No busy cell before/after: use a virtual one at -1 / at C (number of cells).
- FullBlockSize = total size of free blocks filled edge to edge.

| Mode | w_sw | w_R | When |
|---|---|---|---|
| Optimization | 50 | 100 | rho >= 0.85 OR F_norm >= 0.6 |
| Conservation | 150 | 30 | rho < 0.5 AND F_norm < 0.4 |
| Balance | 100 | 60 | otherwise |

rho and F_norm are measured inside the request window only.
F_raw = 1 - sqrt(sum s^2)/sum s; F_norm = (F_raw - F_min)/(F_max - F_min).

## Search
Shortest path over slot x time, with state (slot, time, entry_time).
Edges can be NEGATIVE, so process columns in time order (DAG shortest path).
Do not stop at the first arrival at SINK.

## Known problems
- old/parking_bitmask.py does not select the mode from rho and F_norm.
- "100/100 tests passed" (PDF section 8) proves nothing: expected values came
  from the algorithm itself. Needs differential testing against brute force.
- The PDF's Dijkstra figure says "stop at SINK"; that is wrong (see Search).
- Undecided: keep subtracting PP(before), or count PP(after) only.
- Undecided: clip gaps to the request window (in the design, not in old code).

## Current state
- slot.py: Slot with is_free, book, cancel. test_slot.py: first example test.
- The user is writing two tests himself. Review them, do not write them for him:
  1. Boundary: book only the last cell of an 8-cell slot.
  2. Negative: cancel a range that is half booked, half free.
- Next: nearest busy cell before/after, then gaps and block size.

Run tests: `pip install pytest` then `python -m pytest`
