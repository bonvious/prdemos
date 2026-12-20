"""Extract the flag table from a game install's map configs.

Writes `src/prdemos/_flag_table.json`, the package data the ticket ledger
looks demo flags up in (`issues/closed/2026-12-16_plan_flag-table.md`). Run it once
per game update:

    uv run python scripts/extract_flag_table.py "<install>/mods/pr/levels"

Only AAS layers (`gpm_cq`) of stock maps go in: those in the map gallery's
level list, fetched on each run. An install also holds custom, test and
removed maps; demos on them, and on other modes, fall back to the ledger's
rules that need no table.

Each level's `server.zip` holds `gamemodes/<mode>/<layer>/gameplayobjects.con`
per layer. A control point is an `ObjectTemplate.create ControlPoint` block,
placed by an `Object.create` of the same name. Per layer, keyed by
`controlPointId` (the ID the tracker writes):

- `position`: the placed object's `absolutePosition`
- `area`: `areaValueTeam1`, `areaValueTeam2`, the bleed weight a flag gives
  the team holding it (`updateTicketLoss`, `realityflags.py:132`)
- `cost`: the tickets team 1 and team 2 lose when the flag is captured from
  them, or null for the mode's default. Decoded from
  `enemyTicketLossWhenCaptured` as `getCPTicketLoss` does
  (`realityflags.py:449`): `-1` is free, `0` or unset is the default, else
  the value padded to 4 digits holds team 1's cost, then team 2's.
- `group`, `keep`, `route`: decoded from `supplyGroupId` as `realitycore.py:195`
  does. AAS captures groups in order (`updateObjectives`,
  `gamemodes/cq.py:147`); below 1 is in no group, 99 is always capturable.
  Before the round the game keeps route 0 and one random route, and `keep`
  flags of a group that has more (`setupRoutes`, `gamemodes/cq.py:58`).
- `uncapturable`: `unableToChangeTeam` is 1, as mains are
  (`isCPCapturable`, `realityflags.py:78`)

A property at its `ConfigFlag` default is left out; `position` has none, so
it is always there. A template with no placed object is not on the map and is
skipped. A layer
whose IDs repeat, or whose control point is placed twice, is left out and
reported: the ledger treats it as unknown.
"""

import argparse
import json
import urllib.request
import zipfile
from dataclasses import dataclass, field, fields
from pathlib import Path

from prdemos._flag_table import ConfigFlag

DST = Path(__file__).parent.parent / "src" / "prdemos" / "_flag_table.json"
# The stock levels, keyed by folder name
GALLERY = "https://mapgallery.realitymod.org/json/levels.json"


@dataclass
class _ControlPoint:
    id: int | None = None
    area: list[int] = field(default_factory=lambda: [0, 0])
    cost: list[int] | None = None
    supply_group: list[int] = field(default_factory=lambda: [0, 0, 0])
    uncapturable: bool = False
    positions: list[list[float]] = field(default_factory=list)


def _cost(value: str) -> list[int] | None:
    if value == "-1":
        return [0, 0]
    if value == "0":
        return None
    digits = value.zfill(4)
    return [int(digits[:2]), int(digits[2:])]


def _supply_group(value: str) -> list[int]:
    """Group, keep count and route, decoded as `realitycore.py:195-219` does.

    Five digits are padded to six; six are two digits per number, else one
    each. A number that does not parse, or is missing, is 0, as the game's
    `except: pass` leaves it.
    """
    try:
        if int(value) == -1:
            return [0, 0, 0]
    except ValueError:
        return [0, 0, 0]
    if len(value) == 5:  # noqa: PLR2004 - the game's digit counts, see docstring
        value = "0" + value
    n = 2 if len(value) == 6 else 1  # noqa: PLR2004 - as above
    numbers = []
    for i in range(3):
        try:
            numbers.append(int(value[i * n : (i + 1) * n]))
        except ValueError:
            numbers.append(0)
    return numbers


def _control_points(text: str) -> dict[str, _ControlPoint]:  # noqa: C901 - a flat match, one arm per config property
    """The layer's control point templates by name, with their placements."""
    points: dict[str, _ControlPoint] = {}
    template = placed = None
    for line in text.splitlines():
        # BF2 config is case-insensitive; activeSafe reselects a template
        match line.lower().split():
            case [
                "objecttemplate.create" | "objecttemplate.activesafe",
                "controlpoint",
                name,
                *_,
            ]:
                template = points.setdefault(name, _ControlPoint())
            case ["objecttemplate.create" | "objecttemplate.activesafe", *_]:
                template = None
            case ["objecttemplate.controlpointid", value, *_] if template:
                template.id = int(value)
            case ["objecttemplate.areavalueteam1", value, *_] if template:
                template.area[0] = int(value)
            case ["objecttemplate.areavalueteam2", value, *_] if template:
                template.area[1] = int(value)
            case ["objecttemplate.enemyticketlosswhencaptured", value, *_] if template:
                template.cost = _cost(value)
            case ["objecttemplate.supplygroupid", value, *_] if template:
                template.supply_group = _supply_group(value)
            case ["objecttemplate.unabletochangeteam", value, *_] if template:
                template.uncapturable = value == "1"
            case ["object.create", name, *_]:
                placed = points.get(name)
            case ["object.absoluteposition", value, *_] if placed:
                placed.positions.append([float(c) for c in value.split("/")])
                placed = None
    return points


def _layer(text: str) -> tuple[dict[str, dict], str | None]:
    """The layer's table entry, or a reason to leave the layer out."""
    flags: dict[str, dict] = {}
    for name, cp in _control_points(text).items():
        if not cp.positions:
            continue
        if cp.id is None:
            return {}, f"{name} has no controlPointId"
        if len(cp.positions) > 1:
            return {}, f"{name} is placed {len(cp.positions)} times"
        if str(cp.id) in flags:
            return {}, f"{name} repeats controlPointId {cp.id}"
        group, keep, route = cp.supply_group
        flag = ConfigFlag(
            position=(cp.positions[0][0], cp.positions[0][1], cp.positions[0][2]),
            area=(cp.area[0], cp.area[1]),
            cost=(cp.cost[0], cp.cost[1]) if cp.cost else None,
            group=group,
            keep=keep,
            route=route,
            uncapturable=cp.uncapturable,
        )
        # The reader fills in what is left out from the same defaults
        flags[str(cp.id)] = {
            f.name: getattr(flag, f.name)
            for f in fields(ConfigFlag)
            if getattr(flag, f.name) != f.default
        }
    return flags, None


def main() -> None:
    """Read every layer of the install and write the table."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("levels", type=Path, help="the install's mods/pr/levels")
    args = parser.parse_args()

    # The gallery refuses urllib's default User-Agent with a 403
    request = urllib.request.Request(GALLERY, headers={"User-Agent": "prdemos"})
    with urllib.request.urlopen(request) as response:  # noqa: S310 - a constant https URL
        stock = {level["Key"].lower() for level in json.load(response)}
    installed = {a.parent.name.lower() for a in args.levels.glob("*/server.zip")}
    print(f"not stock, left out: {' '.join(sorted(installed - stock))}")
    if missing := stock - installed:
        print(f"stock but not installed: {' '.join(sorted(missing))}")

    table: dict[str, dict] = {}
    for archive in sorted(args.levels.glob("*/server.zip")):
        level = archive.parent.name.lower()
        if level not in stock:
            continue
        with zipfile.ZipFile(archive) as z:
            for member in z.namelist():
                match member.lower().split("/"):
                    case ["gamemodes", "gpm_cq" as mode, layer, "gameplayobjects.con"]:
                        key = f"{level}/{mode}/{layer}"
                    case _:
                        continue
                flags, problem = _layer(z.read(member).decode("latin-1"))
                if problem:
                    print(f"left out {key}: {problem}")
                elif flags:
                    table[key] = flags

    # One layer per line, so a game update diffs by layer
    lines = [
        f"{json.dumps(k)}:{json.dumps(v, sort_keys=True, separators=(',', ':'))}"
        for k, v in sorted(table.items())
    ]
    DST.write_text("{\n" + ",\n".join(lines) + "\n}\n")
    print(f"{len(table)} layers, {DST.stat().st_size // 1024} KB -> {DST}")


if __name__ == "__main__":
    main()
