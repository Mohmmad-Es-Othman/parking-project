import random

import pytest

from slot import Slot


def test_failed_booking_changes_nothing():
    s = Slot(8)  # Arrange
    s.book(2, 4)
    before = s.bits
    with pytest.raises(ValueError):  # Act
        s.book(4, 6)
    assert s.bits == before  # Assert


def test_first_cell_booking_sets_bit_0():
    s = Slot(8)
    s.book(0, 0)
    assert s.bits == 1  # 2**0 = 1


def test_adjacent_bookings_are_allowed():
    s = Slot(8)
    s.book(2, 4)
    s.book(5, 6)  # starts right after 4: no overlap
    assert s.bits == 124  # 4 + 8 + 16 + 32 + 64


def test_cancel_part_of_a_booking():
    s = Slot(8)
    s.book(2, 4)
    s.cancel(3, 4)
    assert s.bits == 4  # only cell 2 left: 2**2 = 4


def test_book_last_cell_only():
    s = Slot(8)  # cells 0..7
    s.book(7, 7)
    assert s.bits == 128  # 2**7 = 128


def test_cancel_half_booked_range_is_rejected():
    s = Slot(8)
    s.book(2, 3)  # cells 2, 3 busy; 4, 5 free
    with pytest.raises(ValueError):
        s.cancel(2, 5)
    assert s.bits == 12  # unchanged: 4 + 8


# ---- Unit tests: nearest busy cell before / after a cell t ----
# One behaviour per test. Example slot from the PDF: 0 0 1 0 0 1 0 0


@pytest.fixture
def pdf_slot():
    s = Slot(8)
    s.book(2, 2)
    s.book(5, 5)  # bits = 2**2 + 2**5 = 36
    return s


def test_nearest_busy_around_a_free_cell(pdf_slot):
    assert pdf_slot.nearest_busy_before(4) == 2
    assert pdf_slot.nearest_busy_after(4) == 5


def test_nothing_busy_before_gives_virtual_cell_minus_1(pdf_slot):
    assert pdf_slot.nearest_busy_before(1) == -1  # only cell 0 is before 1, free


def test_nothing_busy_after_gives_virtual_cell_c(pdf_slot):
    assert pdf_slot.nearest_busy_after(6) == 8  # only cell 7 is after 6, free


def test_t_itself_is_not_counted(pdf_slot):
    assert pdf_slot.nearest_busy_before(2) == -1  # cell 2 is busy, but it is t
    assert pdf_slot.nearest_busy_after(5) == 8  # cell 5 is busy, but it is t


def test_query_does_not_change_the_slot(pdf_slot):
    pdf_slot.nearest_busy_before(4)
    pdf_slot.nearest_busy_after(4)
    assert pdf_slot.bits == 36


# ---- Boundary tests ----


def test_first_and_last_cell(pdf_slot):
    assert pdf_slot.nearest_busy_before(0) == -1
    assert pdf_slot.nearest_busy_after(0) == 2
    assert pdf_slot.nearest_busy_before(7) == 5
    assert pdf_slot.nearest_busy_after(7) == 8


@pytest.mark.parametrize("method", ["nearest_busy_before", "nearest_busy_after"])
@pytest.mark.parametrize("t", [-1, 8])  # just outside 0 .. 7
def test_cell_outside_the_slot_is_rejected(pdf_slot, method, t):
    with pytest.raises(ValueError, match="invalid time range"):
        getattr(pdf_slot, method)(t)


def test_one_cell_slot():
    s = Slot(1)  # smallest possible slot
    assert s.nearest_busy_before(0) == -1
    assert s.nearest_busy_after(0) == 1
    s.book(0, 0)  # t itself busy: still virtual on both sides
    assert s.nearest_busy_before(0) == -1
    assert s.nearest_busy_after(0) == 1


# ---- Scenario tests: nearest busy cell before / after a cell t ----
# Spec: nearest_busy_before(t) = largest busy cell < t, or -1 if none.
#       nearest_busy_after(t)  = smallest busy cell > t, or cells if none.
# t itself is never counted. Each scenario is one story: the state builds up
# step by step, and every step is checked before the next one.


def test_scenario_one_day_in_a_slot():
    # Given: a 24-hour slot with three bookings
    s = Slot(24)
    s.book(8, 9)
    s.book(13, 15)
    s.book(20, 21)  # busy: 8-9, 13-15, 20-21

    # Then: free hour inside a gap
    assert s.nearest_busy_before(11) == 9
    assert s.nearest_busy_after(11) == 13
    # Then: start of day, nothing before -> virtual cell -1
    assert s.nearest_busy_before(0) == -1
    assert s.nearest_busy_after(0) == 8
    # Then: end of day, nothing after -> virtual cell 24
    assert s.nearest_busy_before(23) == 21
    assert s.nearest_busy_after(23) == 24
    # Then: between the 2nd and 3rd booking
    assert s.nearest_busy_before(17) == 15
    assert s.nearest_busy_after(17) == 20

    # When: the gap 10-12 is filled
    s.book(10, 12)  # busy: 8-15, 20-21
    # Then: t itself is busy, but only its neighbours count
    assert s.nearest_busy_before(11) == 10
    assert s.nearest_busy_after(11) == 12
    assert s.nearest_busy_before(16) == 15
    assert s.nearest_busy_after(16) == 20

    # When: the 13-15 booking is cancelled
    s.cancel(13, 15)  # busy: 8-12, 20-21
    # Then: the free block 13-19 is bounded by 12 and 20
    assert s.nearest_busy_before(14) == 12
    assert s.nearest_busy_after(14) == 20  # block = 20 - 12 - 1 = 7 cells
    assert s.nearest_busy_before(13) == 12
    assert s.nearest_busy_after(13) == 20


def test_scenario_empty_day():
    # Given: nothing booked
    s = Slot(24)
    # Then: both sides are virtual cells, for any t
    for t in (0, 12, 23):
        assert s.nearest_busy_before(t) == -1
        assert s.nearest_busy_after(t) == 24


def test_scenario_full_day():
    # Given: the whole day booked
    s = Slot(24)
    s.book(0, 23)
    # Then: neighbours are always t - 1 and t + 1, except at the edges
    assert s.nearest_busy_before(0) == -1
    assert s.nearest_busy_after(0) == 1
    assert s.nearest_busy_before(12) == 11
    assert s.nearest_busy_after(12) == 13
    assert s.nearest_busy_before(23) == 22
    assert s.nearest_busy_after(23) == 24


def test_scenario_only_first_and_last_hour_booked():
    # Given: busy at 0 and at 23, free 1-22
    s = Slot(24)
    s.book(0, 0)
    s.book(23, 23)
    # Then: every free hour sees the two edges
    for t in (1, 12, 22):
        assert s.nearest_busy_before(t) == 0
        assert s.nearest_busy_after(t) == 23
    # Then: at the busy edges, the far side is virtual
    assert s.nearest_busy_before(0) == -1
    assert s.nearest_busy_after(0) == 23
    assert s.nearest_busy_before(23) == 0
    assert s.nearest_busy_after(23) == 24


# ---- Differential testing: compare with a simple loop (brute force) ----


def test_matches_simple_loop_on_random_slots():
    rng = random.Random(0)  # fixed seed: same slots on every run
    for _ in range(300):
        cells = rng.randint(1, 30)
        s = Slot(cells)
        for c in range(cells):
            if rng.random() < 0.4:
                s.book(c, c)
        busy = [c for c in range(cells) if not s.is_free(c, c)]
        for t in range(cells):
            expected_before = max([c for c in busy if c < t], default=-1)
            expected_after = min([c for c in busy if c > t], default=cells)
            assert s.nearest_busy_before(t) == expected_before
            assert s.nearest_busy_after(t) == expected_after


# ---- gaps(start, end): free cells around a window, and its free block ----


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (3, 4, (0, 0, 2)),  # between busy 2 and 5: fills the block edge to edge
        (0, 0, (0, 1, 2)),  # virtual busy -1 before; cell 1 left free before 2
        (1, 1, (1, 0, 2)),  # cell 0 left free; busy 2 right after
        (6, 6, (0, 1, 2)),  # busy 5 before; cell 7 left free before virtual 8
        (6, 7, (0, 0, 2)),  # busy 5 before, virtual 8 after: edge to edge
    ],
)
def test_gaps_on_pdf_slot(pdf_slot, start, end, expected):
    assert pdf_slot.gaps(start, end) == expected


def test_gaps_on_empty_slot_use_virtual_cells():
    s = Slot(8)
    # before = -1, after = 8: gap_before = 2-(-1)-1 = 2, gap_after = 8-4-1 = 3,
    # block = 8-(-1)-1 = 8
    assert s.gaps(2, 4) == (2, 3, 8)


def test_gaps_of_whole_empty_slot():
    assert Slot(8).gaps(0, 7) == (0, 0, 8)


@pytest.mark.parametrize(("start", "end"), [(1, 3), (2, 2)])
def test_gaps_reject_a_busy_window(pdf_slot, start, end):
    with pytest.raises(ValueError, match="window not free"):
        pdf_slot.gaps(start, end)


@pytest.mark.parametrize(("start", "end"), [(5, 3), (-1, 0), (7, 8)])
def test_gaps_reject_an_invalid_window(pdf_slot, start, end):
    with pytest.raises(ValueError, match="invalid time range"):
        pdf_slot.gaps(start, end)


def test_gaps_do_not_change_the_slot(pdf_slot):
    pdf_slot.gaps(3, 4)
    assert pdf_slot.bits == 36  # still cells 2 and 5 only


def test_gaps_match_simple_loop_on_random_slots():
    rng = random.Random(1)  # fixed seed: same slots on every run
    for _ in range(300):
        cells = rng.randint(1, 30)
        s = Slot(cells)
        for c in range(cells):
            if rng.random() < 0.4:
                s.book(c, c)
        for start in range(cells):
            for end in range(start, cells):
                if not s.is_free(start, end):
                    continue
                left = start  # walk left while the cell before is free
                while left > 0 and s.is_free(left - 1, left - 1):
                    left -= 1
                right = end  # walk right while the cell after is free
                while right < cells - 1 and s.is_free(right + 1, right + 1):
                    right += 1
                expected = (start - left, right - end, right - left + 1)
                assert s.gaps(start, end) == expected
