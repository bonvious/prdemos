# Factions

`ServerDetails.opfor_team` and `blufor_team` are the layer's two faction names, as raw strings. `Faction` lists the game's factions with the name the game shows for each.

```python
import prdemos as prd

details = next(prd.read("tracker.PRdemo"))
details.opfor_team == prd.Faction.TALIBAN  # True on a Taliban layer
prd.Faction(details.opfor_team).display_name  # "Taliban"
```

## Faction

A `StrEnum` whose values are the team names as the game sets them and demos write them (`fsa`, `TALIBAN`, `MEInsurgent`). A member compares equal to its raw name, case included. `Faction(name)` ignores case, as the game does: the `meinsurgent_vehicles` faction writes `meinsurgent` where the other insurgent variants write `MEInsurgent`, so `Faction("meinsurgent")` is `Faction.INSURGENTS` while `"meinsurgent" == Faction.INSURGENTS` is False.

`display_name` is the game's English name for the faction, as on the team pane: `Faction.SYRIAN_REBELS.display_name` is "Syrian Rebels". Era variants share their modern faction's name (`GB82` and `GB` are both "British Armed Forces", `ww2rusearly` and `ww2rus` both "Red Army"); the map tells the era.

The members are the names the game's faction setup can set, plus the two factions of the Andromeda April Fools map; demos from 2023 to 2026 carry these 34 and no others. The fields stay `str` because the layer picks its factions: an old or custom layer can carry a name that is not listed, and `Faction(name)` raises `ValueError` for it (`name in Faction` is exact, so look it up in a `try` to ignore case).

Things the names do not tell:

- `US` is the US Marine Corps and `USA` the US Army.
- A faction is not tied to a side: `fsa` is opfor on some layers and blufor on others.
- A layer's factions change between game versions: Assault on Grozny went from `CHinsurgent` vs `RU` to `chechen90` vs `RU90`, and `SAF` replaced `MEC` and `RU` on the Syrian maps. Take the factions from the demo, not from the layer.
