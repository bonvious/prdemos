"""The map grid: demo positions as the grid references players use.

The grid follows the official map gallery: 13 by 13 squares, columns `A` to
`M` west to east and rows 1 to 13 north to south, centred on the map with a
third of a square of margin on each edge. A square is 75 m per unit of
`ServerDetails.map_size`: 300 m on a 4 km map. Keypads split a square in thirds,
laid out as a numeric keypad. prdemos adds two unofficial extensions: columns
`Z` and `N` and rows 0 and 14 for the margin, and subkeypads, which split a
keypad the same way, only when asked for.
"""

from dataclasses import dataclass
from typing import NamedTuple

from prdemos._messages import Position

# Grid square side in metres per unit of map_size: 300 m on a 4 km map. The
# official map gallery draws a square every 18.75 of the 256 units it scales
# every map to, which is 75 m per 1024 m of world width. The game's own grid
# helper (`getCoordinates`, `realitycore.py:515`) sizes squares as world width
# / 13.64, 0.1% larger: 300.3 m on a 4 km map, about 2 m off at the grid's edge.
_SQUARE_METRES_PER_MAP_SIZE = 75.0
# The 13 official squares plus one unofficial square on each side
_EXTENDED = 15
_COLUMNS = "ZABCDEFGHIJKLMN"


class GridRef(NamedTuple):
    """A map grid reference, `C7`, `C7 kp3` or `C7 kp3 skp5`.

    A reference names an area: a whole square when `keypad` is None, one
    keypad, or one subkeypad of it. `A1` is the north-west corner and `G7`
    holds the map centre. Keypad 7 is north-west and 3 south-east; subkeypads
    split a keypad the same way.
    """

    column: str
    row: int
    keypad: int | None = None
    subkeypad: int | None = None

    def __str__(self) -> str:
        ref = f"{self.column}{self.row}"
        if self.keypad is not None:
            ref += f" kp{self.keypad}"
        if self.subkeypad is not None:
            ref += f" skp{self.subkeypad}"
        return ref

    def contains(self, other: GridRef) -> bool:
        """Whether `other` lies within this area, at any precision.

        `C7` contains `C7 kp3` and `C7 kp3 skp5`; `C7 kp3` does not contain
        `C7`, which is larger.
        """
        if (self.column, self.row) != (other.column, other.row):
            return False
        if self.keypad is not None and self.keypad != other.keypad:
            return False
        return self.subkeypad is None or self.subkeypad == other.subkeypad


@dataclass(frozen=True, slots=True)
class MapGrid:
    """The grid of one map, from `ServerDetails.map_size`.

    `map_size` is the map's width in km as the demo gives it: 1, 2, 4 or 8.
    `GameState.grid` holds the grid of the demo being read.

    The grid follows the official map gallery: 13 by 13 squares of 75 m per km of map
    size (300 m on a 4 km map), centred on the map, columns `A` to `M` west to east,
    rows 1 to 13 north to south. Keypads split a square in thirds, laid out as a numeric
    keypad. The game's own grid helper (`getCoordinates`, realitycore.py:515) makes
    squares 0.1% larger, about 2 m off at the grid's edge on a 4 km map.

    prdemos extends the grid in two unofficial ways: the margin of a third of a square
    that the drawn grid leaves on each edge, and subkeypads, which split a keypad as
    keypads split a square: 33 m on a 4 km map, 8 m on a 1 km map, both well above the
    error of the demo's whole metres.

    ```python
    state = prd.GameState.read("tracker.PRdemo")
    for messages in state:
        for msg in messages:
            match msg:
                case prd.FobAdd(position=pos) if state.grid:
                    print(state.grid.ref(pos))  # C7 kp3
    ```
    """

    map_size: float

    @property
    def square(self) -> float:
        """A grid square's side in metres."""
        return _SQUARE_METRES_PER_MAP_SIZE * self.map_size

    def ref(self, position: Position, *, subkeypad: bool = False) -> GridRef:
        """The grid square and keypad a position lies in, `C7 kp3`.

        With `subkeypad`, also the unofficial subkeypad, `C7 kp3 skp5`. A
        point in the margin outside the drawn grid gets the unofficial column
        `Z` or `N`, or row 0 or 14. A point beyond those, which no real
        position reaches, raises `ValueError`.
        """
        # Distance in squares from the north-west corner of `Z0`
        east = position.x / self.square + _EXTENDED / 2
        south = _EXTENDED / 2 - position.z / self.square
        if not (0 <= east < _EXTENDED and 0 <= south < _EXTENDED):
            msg = f"{position} lies outside the grid of a {self.map_size} km map"
            raise ValueError(msg)
        column, row = int(east), int(south)
        # The same distances in keypads, then in subkeypads, within the square
        keypads_east, keypads_south = (east - column) * 3, (south - row) * 3
        keypad_east, keypad_south = int(keypads_east), int(keypads_south)
        keypad = _numpad_key(keypad_east, keypad_south)
        if not subkeypad:
            return GridRef(_COLUMNS[column], row, keypad)
        sub_east = int((keypads_east - keypad_east) * 3)
        sub_south = int((keypads_south - keypad_south) * 3)
        return GridRef(_COLUMNS[column], row, keypad, _numpad_key(sub_east, sub_south))

    def centre(self, ref: GridRef) -> Position:
        """The centre of a reference's area, at height 0: a grid has no altitude.

        For checking `ref`: rounding to whole metres moves a centre by at most
        half a metre, well inside even a 1 km map's 8 m subkeypad, so `ref`
        gives the same reference back. Raises `ValueError` for a reference off
        the extended grid, or with a subkeypad but no keypad.
        """
        if not _on_grid(ref):
            msg = f"{ref} is not on the grid"
            raise ValueError(msg)
        # Distance in squares from the north-west corner of `Z0`, to the
        # area's north-west corner, then halfway across the area
        east = float(_COLUMNS.index(ref.column))
        south = float(ref.row)
        size = 1.0
        for key in (ref.keypad, ref.subkeypad):
            if key is None:
                break
            size /= 3
            key_east, key_south = _numpad_thirds(key)
            east += key_east * size
            south += key_south * size
        east += size / 2
        south += size / 2
        x = (east - _EXTENDED / 2) * self.square
        z = (_EXTENDED / 2 - south) * self.square
        return Position(round(x), 0, round(z))


def _on_grid(ref: GridRef) -> bool:
    keys = (None, *range(1, 10))
    return (
        ref.column in _COLUMNS
        and 0 <= ref.row < _EXTENDED
        and ref.keypad in keys
        and ref.subkeypad in keys
        and not (ref.keypad is None and ref.subkeypad is not None)
    )


def _numpad_key(east: int, south: int) -> int:
    """The numeric keypad key of a cell in a 3 by 3 split, 0 to 2 each way."""
    return 7 + east - 3 * south


def _numpad_thirds(key: int) -> tuple[int, int]:
    """A numeric keypad key's cell, 0 to 2 east and 0 to 2 south."""
    return (key - 1) % 3, 2 - (key - 1) // 3
