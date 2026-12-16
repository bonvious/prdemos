# Factions

`ServerDetails.opfor_team` and `blufor_team` are the layer's two faction names, as raw strings. `Faction` lists the known ones with a name for people.

```python
import prdemos as prd

details = next(prd.read("tracker.PRdemo"))
details.opfor_team == prd.Faction.TALIBAN  # True on a Taliban layer
prd.Faction(details.opfor_team).full_name  # "Taliban"
```

## Faction

A `StrEnum` whose values are the names as demos write them, case included (`fsa`, `TALIBAN`, `MEInsurgent`). A member compares equal to its raw name. `full_name` is the name for people, e.g. `Faction.USMC.full_name` is "United States Marine Corps".

The fields stay `str` because the layer declares its factions and the game keeps no list of them. An old or custom layer can carry a name that is not listed; `Faction(name)` raises `ValueError` for it, and `name in Faction` checks first. The members are the 34 names found across 478 layers of 26,728 demos from 2023 to 2026.

Things the names do not tell:

- `US` is the US Marine Corps and `USA` the US Army.
- A faction is not tied to a side: `fsa` is opfor on some layers and blufor on others.
- A layer's factions change between game versions: Assault on Grozny went from `CHinsurgent` vs `RU` to `chechen90` vs `RU90`, and `SAF` replaced `MEC` and `RU` on the Syrian maps. Take the factions from the demo, not from the layer.

The full names come from player knowledge, not the game files.
