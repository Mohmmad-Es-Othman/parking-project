import pytest
from garage import Garage


def test_new_garage_has_free_slots_of_same_length():
    g = Garage(3)
    assert [s.cells for s in g.slots] == [24, 24, 24]
    assert [s.bits for s in g.slots] == [0, 0, 0]


def test_booking_one_slot_leaves_others_free():
    g = Garage(3)
    g.book(0, 14, 17)
    assert [s.bits for s in g.slots] == [245760, 0, 0]   # 2**14+2**15+2**16+2**17


def test_book_then_cancel_returns_to_free():
    g = Garage(3)
    g.book(1, 0, 5)
    g.cancel(1, 0, 5)
    assert [s.bits for s in g.slots] == [0, 0, 0]


def test_slot_index_outside_garage_is_rejected():
    g = Garage(3)                     # valid indexes: 0, 1, 2
    with pytest.raises(ValueError):
        g.book(3, 0, 0)               # first index above the range
    with pytest.raises(ValueError):
        g.book(-1, 0, 0)              # first index below the range
    assert [s.bits for s in g.slots] == [0, 0, 0]


def test_garage_without_slots_is_rejected():
    with pytest.raises(ValueError):
        Garage(0)


# ---- Given-When-Then style, with a fixture and parametrize ----

@pytest.fixture
def garage():
    return Garage(3)                  # Given: 3 free slots of 24 cells


def test_last_slot_and_last_cell_can_be_booked(garage):
    garage.book(2, 23, 23)            # When: last slot, last hour
    assert [s.bits for s in garage.slots] == [0, 0, 8388608]   # Then: 2**23


def test_same_hours_in_two_slots_are_allowed(garage):
    garage.book(0, 14, 17)            # When: same window in slots 0 and 1
    garage.book(1, 14, 17)
    assert [s.bits for s in garage.slots] == [245760, 245760, 0]


def test_cell_after_end_of_day_is_rejected(garage):
    with pytest.raises(ValueError):   # When: cell 24 does not exist
        garage.book(0, 23, 24)
    assert [s.bits for s in garage.slots] == [0, 0, 0]          # Then


@pytest.mark.parametrize("r", [-1, 3])
def test_cancel_with_invalid_slot_is_rejected(garage, r):
    garage.book(2, 0, 0)              # Given: last slot has cell 0 busy
    with pytest.raises(ValueError):   # When
        garage.cancel(r, 0, 0)
    assert [s.bits for s in garage.slots] == [0, 0, 1]          # Then


def test_cancel_half_booked_range_in_garage_is_rejected(garage):
    garage.book(1, 10, 11)            # Given: cells 10, 11 busy; 12, 13 free
    with pytest.raises(ValueError):   # When
        garage.cancel(1, 10, 13)
    assert [s.bits for s in garage.slots] == [0, 3072, 0]       # Then: 2**10 + 2**11


def test_book_cancel_book_again(garage):
    garage.book(0, 8, 9)              # When: free -> busy -> free -> busy
    garage.cancel(0, 8, 9)
    garage.book(0, 8, 9)
    assert [s.bits for s in garage.slots] == [768, 0, 0]        # Then: 2**8 + 2**9


def test_custom_cells_apply_to_every_slot():
    g = Garage(2, cells=8)            # Given/When
    assert [s.cells for s in g.slots] == [8, 8]                 # Then
