# map grid

`prd.MapGrid` turns demo positions into the grid references players use: `C7 kp3` instead of a pair of coordinates.

```python
import prdemos as prd

state = prd.GameState(prd.read("tracker.PRdemo"))
for messages in state.advance():
    for msg in messages:
        match msg:
            case prd.FobAdd(position=pos) if state.grid:
                print(state.grid.ref(pos))  # C7 kp3
```

`state.grid` is the grid of the demo being read, from `ServerDetails.map_size`, and None if the demo omits the map size. `prd.MapGrid(map_size)` builds one directly: `map_size` is the map's width in km, always 1, 2, 4 or 8 in demos, so a known map size can be passed as a number.

## The grid

The grid follows the official map gallery: 13 by 13 squares of 75 m per km of map size (300 m on a 4 km map), centred on the map, columns `A` to `M` west to east, rows 1 to 13 north to south. Keypads split a square in thirds, laid out as a numeric keypad, 7 north-west and 3 south-east. The game's own grid helper (`getCoordinates`, `realitycore.py:515`) makes squares 0.1% larger, about 2 m off at the grid's edge on a 4 km map.

prdemos extends the grid in two unofficial ways:

- The drawn grid leaves a third of a square of margin on each edge. Positions there get column `Z` west of `A` or `N` east of `M`, and row 0 north of 1 or 14 south of 13.
- Subkeypads split a keypad the same way as keypads split a square: 33 m on a 4 km map, 8 m on a 1 km map, both well above the error of the demo's whole metres. They appear only when asked for: `grid.ref(pos, subkeypad=True)` gives `C7 kp3 skp5`.

## GridRef

`grid.ref(pos)` returns a `GridRef(column, row, keypad, subkeypad)`. A reference names an area: `GridRef("C", 7)` is the whole square, `GridRef("C", 7, 3)` one keypad of it. `str(ref)` reads as players write it, `C7`, `C7 kp3` or `C7 kp3 skp5`.

`area.contains(ref)` tells whether a reference lies within an area at any precision: `GridRef("C", 7).contains(state.grid.ref(pos))` is true anywhere in C7. A keypad does not contain its square, which is larger.

`grid.centre(ref)` goes back to the centre of a reference's area, at height 0, for checking a reference against the map.
