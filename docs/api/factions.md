# Factions

`ServerDetails.opfor_team` and `blufor_team` are the layer's two faction names, as raw strings. `Faction` lists the game's factions for comparing, and `faction_name` gives the name the game shows.

```python
import prdemos as prd

details = next(prd.read("tracker.PRdemo"))
details.opfor_team == prd.Faction.TALIBAN  # True on a Taliban layer
prd.faction_name(details.opfor_team)  # "Taliban"
```

## Faction

A `StrEnum` whose values are the team names as the game sets them and demos write them, case included (`fsa`, `TALIBAN`, `MEInsurgent`). A member compares equal to its raw name, so comparing and `match` need no conversion.

`Faction(name)` ignores case, as the game does: `Faction("chinsurgent")` is `Faction.MILITIA`, and an unlisted name raises `ValueError`. Only that lookup folds case. `in` and `==` stay exact, so `"chinsurgent" in prd.Faction` is false, and so is `prd.Faction("chinsurgent") == "chinsurgent"`: compare members with members.

The members are the names the game's faction setup can set, plus the two factions of the Andromeda April Fools map; demos from 2023 to 2026 carry these 34 and no others. The fields stay `str` because the layer picks its factions, and an old or custom layer can carry a name that is not listed.

## faction_name(name)

The game's English name for a faction, as on the team pane: `faction_name("fsa")` is "Syrian Rebels". Takes a raw name or a `Faction`. Ignores case, as the game does: the `meinsurgent_vehicles` faction writes `meinsurgent` where the other insurgent variants write `MEInsurgent`. An unlisted name comes back unchanged. Era variants share their modern faction's name (`GB82` and `GB` are both "British Armed Forces", `ww2rusearly` and `ww2rus` both "Red Army"); the map tells the era.

## Things the names do not tell

- `US` is the US Marine Corps and `USA` the US Army.
- A faction is not tied to a side: `fsa` is opfor on some layers and blufor on others.
- A layer's factions change between game versions: Assault on Grozny went from `CHinsurgent` vs `RU` to `chechen90` vs `RU90`, and `SAF` replaced `MEC` and `RU` on the Syrian maps. Take the factions from the demo, not from the layer.
- `meinsurgent` does not compare equal to `Faction.INSURGENTS`, but `Faction("meinsurgent")` finds it; no demo so far carries it.
