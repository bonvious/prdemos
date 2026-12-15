"""Extract the flag table from a game install's map configs.

Writes `src/prdemos/_flag_table.json`, the package data the ticket ledger
looks demo flags up in (`issues/2026-12-15_grill_ledger-implementation.md`,
branch 5). Run it once per game update:

    uv run python scripts/extract_flag_table.py "<install>/mods/pr/levels"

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

A template with no placed object is not on the map and is skipped. A layer
whose IDs repeat, or whose control point is placed twice, is left out and
reported: the ledger treats it as unknown.
"""

import argparse
import json
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

DST = Path(__file__).parent.parent / "src" / "prdemos" / "_flag_table.json"


@dataclass
class _ControlPoint:
    id: int | None = None
    area: list[int] = field(default_factory=lambda: [0, 0])
    cost: list[int] | None = None
    positions: list[list[float]] = field(default_factory=list)


def _cost(value: str) -> list[int] | None:
    if value == "-1":
        return [0, 0]
    if value == "0":
        return None
    digits = value.zfill(4)
    return [int(digits[:2]), int(digits[2:])]


def _control_points(text: str) -> dict[str, _ControlPoint]:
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
        flags[str(cp.id)] = {
            "position": cp.positions[0],
            "area": cp.area,
            "cost": cp.cost,
        }
    return flags, None


def main() -> None:
    """Read every layer of the install and write the table."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("levels", type=Path, help="the install's mods/pr/levels")
    args = parser.parse_args()

    table: dict[str, dict] = {}
    for archive in sorted(args.levels.glob("*/server.zip")):
        level = archive.parent.name.lower()
        with zipfile.ZipFile(archive) as z:
            for member in z.namelist():
                match member.lower().split("/"):
                    case ["gamemodes", mode, layer, "gameplayobjects.con"]:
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
