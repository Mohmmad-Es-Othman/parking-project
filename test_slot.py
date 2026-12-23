import pytest
from slot import Slot


def test_failed_booking_changes_nothing():
    s = Slot(8)                       # Arrange
    s.book(2, 4)
    before = s.bits
    with pytest.raises(ValueError):   # Act
        s.book(4, 6)
    assert s.bits == before           # Assert


def test_first_cell_booking_sets_bit_0():
    s = Slot(8)
    s.book(0, 0)
    assert s.bits == 1                # 2**0 = 1


def test_adjacent_bookings_are_allowed():
    s = Slot(8)
    s.book(2, 4)
    s.book(5, 6)                      # starts right after 4: no overlap
    assert s.bits == 124              # 4 + 8 + 16 + 32 + 64


def test_cancel_part_of_a_booking():
    s = Slot(8)
    s.book(2, 4)
    s.cancel(3, 4)
    assert s.bits == 4                # only cell 2 left: 2**2 = 4


def test_book_last_cell_only():
    s = Slot(8)                       # cells 0..7
    s.book(7, 7)
    assert s.bits == 128              # 2**7 = 128


def test_cancel_half_booked_range_is_rejected():
    s = Slot(8)
    s.book(2, 3)                      # cells 2, 3 busy; 4, 5 free
    with pytest.raises(ValueError):
        s.cancel(2, 5)
    assert s.bits == 12               # unchanged: 4 + 8
