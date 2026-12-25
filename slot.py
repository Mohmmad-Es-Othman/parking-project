class Slot:
    def __init__(self, cells):
        if cells <= 0:
            raise ValueError("cells must be positive")
        self.cells = cells
        self.bits = 0  # all cells free

    def _mask(self, start, end):  # ones from start to end (inclusive)
        if not (0 <= start <= end < self.cells):
            raise ValueError("invalid time range")
        return ((1 << (end - start + 1)) - 1) << start

    def is_free(self, start, end):
        return self.bits & self._mask(start, end) == 0

    def book(self, start, end):
        if not self.is_free(start, end):
            raise ValueError("already booked")
        self.bits |= self._mask(start, end)

    def cancel(self, start, end):
        mask = self._mask(start, end)
        if self.bits & mask != mask:
            raise ValueError("range is not fully booked")
        self.bits &= ~mask

    def _check_cell(self, t):
        if not (0 <= t < self.cells):
            raise ValueError("invalid time range")

    def nearest_busy_before(self, t):  # largest busy cell < t, else -1
        self._check_cell(t)
        below = self.bits & ((1 << t) - 1)  # keep only cells 0 .. t-1
        return below.bit_length() - 1  # highest set bit; -1 if none

    def nearest_busy_after(self, t):  # smallest busy cell > t, else cells
        self._check_cell(t)
        above = self.bits >> (t + 1)  # cell t+1 becomes bit 0
        if above == 0:
            return self.cells
        lowest = above & -above  # keep only the lowest set bit
        return t + lowest.bit_length()  # (t + 1) + (bit_length - 1)

    def gaps(self, start, end):  # (gap_before, gap_after, block) of a free window
        if not self.is_free(start, end):  # is_free also rejects an invalid range
            raise ValueError("window not free")
        before = self.nearest_busy_before(start)  # -1 if none
        after = self.nearest_busy_after(end)  # cells if none
        return start - before - 1, after - end - 1, after - before - 1
