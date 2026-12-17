import pytest

from prdemos._messages import Position


def test_position_ground_range_zero():
    pos1 = Position(0, 0, 0)
    pos2 = Position(0, 100, 0)
    assert pos1.ground_range(pos2) == pytest.approx(0)


def test_position_slanted_range_nonzero():
    pos1 = Position(0, 0, 0)
    pos2 = Position(0, 100, 0)
    assert pos1.slant_range(pos2) == pytest.approx(100)
