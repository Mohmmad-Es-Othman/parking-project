import pytest

from slot import Slot


@pytest.mark.parametrize(
    ("t", "expected"),
    [
        (0, -1),  # No busy cell has an index smaller than 0.
        (2, -1),  # No busy cell has an index smaller than 2.
        (3, 2),  # Cell 2 is the largest busy index smaller than 3.
        (5, 2),  # Cell 2 is the largest busy index smaller than 5.
        (7, 5),  # Cell 5 is the largest busy index smaller than 7.
    ],
)
def test_before_returns_nearest_busy_cell_for_spec_examples(t, expected):
    slot = Slot(8)
    slot.book(2, 2)
    slot.book(5, 5)

    assert slot.nearest_busy_before(t) == expected


@pytest.mark.parametrize(
    ("t", "expected"),
    [
        (0, 2),  # Cell 2 is the smallest busy index greater than 0.
        (2, 5),  # Cell 5 is the smallest busy index greater than 2.
        (3, 5),  # Cell 5 is the smallest busy index greater than 3.
        (5, 8),  # No busy cell has an index greater than 5.
        (7, 8),  # No busy cell has an index greater than 7.
    ],
)
def test_after_returns_nearest_busy_cell_for_spec_examples(t, expected):
    slot = Slot(8)
    slot.book(2, 2)
    slot.book(5, 5)

    assert slot.nearest_busy_after(t) == expected


@pytest.mark.parametrize("t", range(8))
def test_before_returns_minus_one_for_empty_slot(t):
    slot = Slot(8)

    assert slot.nearest_busy_before(t) == -1


@pytest.mark.parametrize("t", range(8))
def test_after_returns_cells_for_empty_slot(t):
    slot = Slot(8)

    assert slot.nearest_busy_after(t) == 8


def test_before_returns_minus_one_for_first_cell():
    slot = Slot(8)
    slot.book(0, 0)

    assert slot.nearest_busy_before(0) == -1


def test_after_returns_cells_for_last_cell():
    slot = Slot(8)
    slot.book(7, 7)

    assert slot.nearest_busy_after(7) == 8


def test_before_returns_minus_one_when_only_busy_cell_is_t():
    slot = Slot(8)
    slot.book(3, 3)

    assert slot.nearest_busy_before(3) == -1


def test_after_returns_cells_when_only_busy_cell_is_t():
    slot = Slot(8)
    slot.book(3, 3)

    assert slot.nearest_busy_after(3) == 8


def test_before_returns_nearest_of_several_busy_cells():
    slot = Slot(8)
    slot.book(1, 1)
    slot.book(3, 3)
    slot.book(6, 6)

    assert slot.nearest_busy_before(5) == 3  # 3 is the largest busy index below 5.


def test_after_returns_nearest_of_several_busy_cells():
    slot = Slot(8)
    slot.book(1, 1)
    slot.book(3, 3)
    slot.book(6, 6)

    assert slot.nearest_busy_after(2) == 3  # 3 is the smallest busy index above 2.


def test_before_returns_cells_minus_one_for_full_slot():
    slot = Slot(8)
    slot.book(0, 7)

    assert slot.nearest_busy_before(7) == 6  # Cell 6 is the largest index below 7.


def test_after_returns_one_for_full_slot():
    slot = Slot(8)
    slot.book(0, 7)

    assert slot.nearest_busy_after(0) == 1  # Cell 1 is the smallest index above 0.


def test_before_returns_minus_one_for_slot_of_one_cell():
    slot = Slot(1)
    slot.book(0, 0)

    assert slot.nearest_busy_before(0) == -1


def test_after_returns_cells_for_slot_of_one_cell():
    slot = Slot(1)
    slot.book(0, 0)

    assert slot.nearest_busy_after(0) == 1


def test_before_raises_value_error_for_negative_t():
    slot = Slot(8)

    with pytest.raises(ValueError, match="^invalid time range$"):
        slot.nearest_busy_before(-1)


def test_before_raises_value_error_for_t_equal_to_cells():
    slot = Slot(8)

    with pytest.raises(ValueError, match="^invalid time range$"):
        slot.nearest_busy_before(8)


def test_after_raises_value_error_for_negative_t():
    slot = Slot(8)

    with pytest.raises(ValueError, match="^invalid time range$"):
        slot.nearest_busy_after(-1)


def test_after_raises_value_error_for_t_equal_to_cells():
    slot = Slot(8)

    with pytest.raises(ValueError, match="^invalid time range$"):
        slot.nearest_busy_after(8)


def test_nearest_busy_before_does_not_change_slot():
    slot = Slot(8)
    slot.book(2, 2)
    slot.book(5, 5)

    before = [slot.is_free(i, i) for i in range(8)]

    slot.nearest_busy_before(4)

    after = [slot.is_free(i, i) for i in range(8)]

    assert after == before


def test_nearest_busy_after_does_not_change_slot():
    slot = Slot(8)
    slot.book(2, 2)
    slot.book(5, 5)

    before = [slot.is_free(i, i) for i in range(8)]

    slot.nearest_busy_after(4)

    after = [slot.is_free(i, i) for i in range(8)]

    assert after == before
