# Parking slot allocation: handoff from a claude.ai chat

## Goal
Choose the best slot(s) for each parking reservation. We are now rebuilding the
code step by step, together, and the user is learning QA along the way.

## How to work with the user
- Reply in Arabic (Levantine dialect is fine). Words inside images: English only.
- Do only what is asked. Do not change other code or add extra deliverables.
- Small steps. Name each test technique by its scientific name.
- Justify numbers exactly; he checks them.
- Before writing tests, ask whether he writes them or you do. Compute expected
  values by hand, and check each new test catches a planted bug (mutation).
- Never commit or push until the user says OK. Branches: feature/<name>, merged
  into main with --no-ff. Commit messages: short imperative subject, then why.
- The user works in VS Code on Windows.

## Model
- Garage = N slots. Slot = one integer bitmask, bit i = time cell i, 1 = busy.
- Request = contiguous window [start..end], inclusive. A booking may switch slots.
- One cell = one hour; a day = 24 cells (DAY_CELLS in garage.py). Changing the
  cell size would change K and w_R too.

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

## Decisions taken (with reasons)
- Bitmask per slot, not a list, intervals or a 2D grid: fastest is_free in our
  measurements, and one copy of the state. old/ keeps grid + row_mask and must
  rebuild them after every change; avoid that.
- Garage holds a list of Slot (composition, not inheritance) and delegates to
  them. Logic on bits stays in Slot (single responsibility).
- Garage.cells and Garage.n_slots are read-only properties computed from the
  slots, so each number is stored in one place. Garage._slot rejects r < 0,
  because slots[-1] would silently reach the last slot.

## Current state (main)
- slot.py: Slot(cells) with is_free, book, cancel.
- garage.py: Garage(n_slots, cells=24) with book(r, start, end), cancel(...).
- Tests: 19 pass (test_slot.py 6, test_garage.py 13 incl. a fixture and
  parametrize, Given-When-Then comments).
- Open, not done:
  - slot.py lines 4 and 10 not covered: Slot(0), invalid range on a Slot.
  - Optional: pytest.raises(..., match="invalid slot") in the parametrize test.
  - g.slots is a public list, so a slot of another length can be put in it;
    a tuple would block that. User chose to keep the list for now.
  - Garage.is_free(r, start, end) is not added yet; the search will need it.
  - The PDF says "well under a millisecond" per request; not measured in Python.
- Next: nearest busy cell before/after, then gaps and block size.

Run tests: `pip install pytest` then `python -m pytest -v`
