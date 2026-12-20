"""The stock AAS layers' flags as their map configs set them.

The demo lists each flag's ID, owner, position and radius, but not what the
game decides from config: the order flags fall in, which are mains, their
bleed weight. `_flag_table.json` holds that per layer, extracted from a game
install by `scripts/extract_flag_table.py` (see there for the fields).
`layer_flags` looks a round up and checks its flags fit, so a demo from an
older game version or a custom map is unknown, never misread.
"""

import json
import math
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Any

from prdemos._messages import FlagListRecord, MapInfo

# The demo writes positions as whole metres (`positionToByteString`,
# `realitytracker.py:186`); the config's are exact
_POSITION_TOLERANCE = 2.0

# Always capturable, outside the group order (`gamemodes/cq.py:7`). Likely
# dead code: no stock AAS layer has a flag in it (2026-12-16)
ALWAYS_CAPTURABLE = 99


@dataclass(frozen=True, slots=True)
class ConfigFlag:
    """A flag as its layer's config sets it, from the table prdemos ships.

    The table holds the stock AAS layers, the maps in the official map gallery's list,
    read from the game's configs. A round's layer is known when its flags fit the table:
    each flag at its config position (2 m tolerance, the demo writes whole metres),
    every main present, and the flags one pick the game could make (route 0 plus one
    random route, each group's kept count). The tracker lists only the flags the game
    kept, so the picks show in the demo. Custom maps, other modes and older layouts are
    unknown.

    The defaults are the game's for a property the config leaves unset, and the table
    leaves a property out when it has its default.
    """

    position: tuple[float, float, float]
    area: tuple[int, int] = (0, 0)
    """Bleed weight the flag gives team 1, team 2 when holding it."""
    cost: tuple[int, int] | None = None
    """Tickets team 1, team 2 lose when it is captured from them; None is the mode's
    default.
    """
    group: int = 0
    """From `supplyGroupId`: the flag's place in the capture order, below 1 for none."""
    keep: int = 0
    """From `supplyGroupId`: how many flags of the group the game keeps."""
    route: int = 0
    """From `supplyGroupId`: the flag's route; the game keeps route 0 and one random
    other.
    """
    uncapturable: bool = False
    """`unableToChangeTeam`: a main."""


type Layer = dict[int, ConfigFlag]


@cache
def _table() -> dict[str, Layer]:
    raw = json.loads(files("prdemos").joinpath("_flag_table.json").read_text())
    return {
        key: {int(id_): _flag(flag) for id_, flag in flags.items()}
        for key, flags in raw.items()
    }


def _flag(raw: dict[str, Any]) -> ConfigFlag:
    """A table entry as a flag; what it leaves out takes `ConfigFlag`'s default."""
    values: dict[str, Any] = {
        k: tuple(v) if isinstance(v, list) else v for k, v in raw.items()
    }
    return ConfigFlag(**values)


def layer_flags(info: MapInfo, flags: Iterable[FlagListRecord]) -> Layer | None:
    """The config of the round's flags, or None if the layer is unknown."""
    flags = list(flags)
    layer = _table().get(_key(info))
    if layer is None or mismatch(layer, flags):
        return None
    return {f.id: layer[f.id] for f in flags}


def mismatch(layer: Layer, flags: list[FlagListRecord]) -> str | None:  # noqa: PLR0911 - one return per check, each its reason
    """Why the round's flags do not fit the layer's config, or None.

    They fit when they are the flags the game keeps after its picks
    (`setupRoutes`, `setupFlags`, `gamemodes/cq.py:58-113`): every main, and
    of the capturable flags in a group, route 0's and one other route's,
    where a route's group replaces route 0's group of the same number, and
    of a group with more flags than its `keep`, `keep` of them. A capturable
    flag in no group is deleted. The random picks are what the demo shows.
    """
    for f in flags:
        config = layer.get(f.id)
        if config is None:
            return f"flag {f.id} is not in the config"
        if math.dist(f.position, config.position) > _POSITION_TOLERANCE:
            return f"flag {f.id} is not at its config position"
    present = {f.id for f in flags}
    if missing := [i for i, c in layer.items() if c.uncapturable and i not in present]:
        return f"mains {missing} are missing"
    kept = {i: c for i, c in layer.items() if i in present and not c.uncapturable}
    if stray := [i for i, c in kept.items() if c.group < 1]:
        return f"flags {stray} are in no group"
    routes = {c.route for c in kept.values()} - {0}
    if len(routes) > 1:
        return f"flags of routes {sorted(routes)}"
    route = routes.pop() if routes else 0
    if route == 0 and any(
        c.route for c in layer.values() if not c.uncapturable and c.group >= 1
    ):
        return "no route picked"
    return _group_mismatch(layer, kept, route)


def _group_mismatch(layer: Layer, kept: Layer, route: int) -> str | None:
    """Why the kept flags are not the game's pick of each group, or None."""
    groups: dict[tuple[int, int], list[ConfigFlag]] = {}
    for c in layer.values():
        if not c.uncapturable and c.group >= 1:
            groups.setdefault((c.route, c.group), []).append(c)
    # The picked route's group replaces route 0's of the same number
    active = {g: fs for (r, g), fs in groups.items() if r == 0}
    active.update({g: fs for (r, g), fs in groups.items() if r == route and r})
    for group, configs in active.items():
        want = len(configs)
        keeps = {c.keep for c in configs}
        if len(keeps) > 1:
            # The game takes one of them, by an order the config does not fix
            return f"group {group} mixes keep counts {sorted(keeps)}"
        keep = keeps.pop()
        if 0 < want - keep < want:
            want = keep
        have = sum(1 for c in kept.values() if c.group == group)
        if have != want:
            return f"group {group} has {have} flags, the game keeps {want}"
    return None


def _key(info: MapInfo) -> str:
    return f"{info.name.lower()}/{info.gamemode.lower()}/{info.layer}"
