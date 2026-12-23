from slot import Slot

DAY_CELLS = 24                                 # one-hour cells in a day


class Garage:
    def __init__(self, n_slots, cells=DAY_CELLS):
        if n_slots <= 0:
            raise ValueError("n_slots must be positive")
        self.slots = [Slot(cells) for _ in range(n_slots)]   # same cells for all

    @property
    def cells(self):                           # stored only inside the slots
        return self.slots[0].cells

    @property
    def n_slots(self):                         # stored only as len(slots)
        return len(self.slots)

    def _slot(self, r):
        if not (0 <= r < self.n_slots):        # blocks negative indexes too
            raise ValueError("invalid slot")
        return self.slots[r]

    def book(self, r, start, end):
        self._slot(r).book(start, end)

    def cancel(self, r, start, end):
        self._slot(r).cancel(start, end)
