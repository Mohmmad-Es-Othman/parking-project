import pytest
from slot import Slot


def test_failed_booking_changes_nothing():
    s = Slot(8)                       # Arrange
    s.book(2, 4)
    before = s.bits
    with pytest.raises(ValueError):   # Act
        s.book(4, 6)
    assert s.bits == before           # Assert
