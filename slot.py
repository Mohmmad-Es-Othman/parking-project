class Slot:
    def __init__(self, cells):
        if cells <= 0:
            raise ValueError("cells must be positive")
        self.cells = cells
        self.bits = 0                      # all cells free

    def _mask(self, start, end):           # ones from start to end (inclusive)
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
