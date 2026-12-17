"""The map grid, on a 4 km map unless a test says otherwise: 300 m squares."""

import pytest

import prdemos as prd
from prdemos import GridRef, MapGrid, Position

GRID = MapGrid(4)


def test_map_centre_is_g7_kp5() -> None:
    assert GRID.ref(Position(0, 0, 0)) == GridRef("G", 7, 5)


def test_subkeypad_only_when_asked() -> None:
    assert GRID.ref(Position(0, 0, 0), subkeypad=True) == GridRef("G", 7, 5, 5)


def test_north_west_corner_is_a1_kp7() -> None:
    # The drawn grid ends 6.5 squares from the centre
    assert GRID.ref(Position(-1949, 0, 1949)) == GridRef("A", 1, 7)


def test_margin_gets_unofficial_squares() -> None:
    # Just past the south-west edge: the north-east keypad of Z14
    assert GRID.ref(Position(-1951, 0, -1951)) == GridRef("Z", 14, 9)


def test_beyond_the_margin_raises() -> None:
    with pytest.raises(ValueError, match="outside the grid"):
        GRID.ref(Position(2250, 0, 0))


@pytest.mark.parametrize("map_size", [1, 2, 4, 8])
def test_every_subkeypad_centre_maps_back_to_its_ref(map_size: int) -> None:
    grid = MapGrid(map_size)
    for column in "ZABCDEFGHIJKLMN":
        for row in range(15):
            for keypad in range(1, 10):
                for subkeypad in range(1, 10):
                    ref = GridRef(column, row, keypad, subkeypad)
                    assert grid.ref(grid.centre(ref), subkeypad=True) == ref


def test_square_centre_is_keypad_5_subkeypad_5() -> None:
    centre = GRID.centre(GridRef("C", 7))
    assert GRID.ref(centre, subkeypad=True) == GridRef("C", 7, 5, 5)


def test_subkeypad_without_keypad_is_not_on_the_grid() -> None:
    with pytest.raises(ValueError, match="not on the grid"):
        GRID.centre(GridRef("C", 7, None, 5))


def test_square_contains_its_keypads_and_subkeypads() -> None:
    square = GridRef("C", 7)
    assert square.contains(GridRef("C", 7, 3))
    assert square.contains(GridRef("C", 7, 3, 5))
    assert not square.contains(GridRef("C", 8, 3))


def test_keypad_does_not_contain_its_square() -> None:
    assert not GridRef("C", 7, 3).contains(GridRef("C", 7))


def test_grid_ref_reads_as_players_write_it() -> None:
    assert str(GridRef("C", 7)) == "C7"
    assert str(GridRef("C", 7, 3)) == "C7 kp3"
    assert str(GridRef("C", 7, 3, 5)) == "C7 kp3 skp5"


def test_game_state_takes_the_grid_from_server_details() -> None:
    details = prd.ServerDetails(
        version=1,
        demo_time_per_tick=0.5,
        ip_port="",
        server_name="",
        max_players=100,
        round_length=0,
        briefing_time=0,
        map=prd.MapInfo("kashan_desert", "gpm_cq", 64),
        blufor_team="US",
        opfor_team="MEC",
        start_time=0,
        tickets1=0,
        tickets2=0,
        map_size=4.0,
    )
    state = prd.GameState([details])
    for _ in state.advance():
        pass
    assert state.grid == MapGrid(4.0)
