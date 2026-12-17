"""Spike: which faction names demos carry, across every layer.

Usage: uv run python scripts/spikes/factions.py DEMO_OR_DIR...

A directory stands for every demo under it, at any depth.

Groups the demos by the map, mode and layer in their file name and reads
the oldest and the newest of each, `ServerDetails` only. Prints:
- each faction name with the number of layers it is on and one example;
- the layers whose factions differ between their oldest and newest demo;
- the demos that could not be read.

File names are the tracker's `tracker_YYYY_MM_DD_HH_MM_SS_<layer>.PRdemo`;
other names are skipped. The faction names and layer come from the
message itself, not the file name.
"""

import re
import sys
from collections import defaultdict
from pathlib import Path

import prdemos as prd

NAME = re.compile(r"tracker_(\d{4}(?:_\d\d){5})_(.+)\.PRdemo")


def main() -> None:
    by_layer: dict[str, list[tuple[str, str]]] = defaultdict(list)
    skipped = 0
    for arg in map(Path, sys.argv[1:]):
        for path in arg.rglob("*.PRdemo") if arg.is_dir() else [arg]:
            m = NAME.fullmatch(path.name)
            if m is None:
                skipped += 1
                continue
            by_layer[m[2]].append((m[1], str(path)))

    layers: dict[str, set[str]] = defaultdict(set)  # faction -> layers
    changed: list[str] = []
    unreadable: list[str] = []
    for key, demos in sorted(by_layer.items()):
        demos.sort()
        picks = [demos[0], demos[-1]] if len(demos) > 1 else demos
        seen: list[tuple[str, str]] = []  # (date, "opfor vs blufor")
        for date, path in picks:
            try:
                details = next(prd.read(path, limit=1))
            except Exception as e:  # noqa: BLE001 - a spike reports any broken demo and moves on
                unreadable.append(f"{path}: {e!r}")
                continue
            if not isinstance(details, prd.ServerDetails):
                unreadable.append(f"{path}: starts with {type(details).__name__}")
                continue
            m = details.map
            layer = f"{m.name} {m.gamemode} {m.layer}"
            for faction in (details.opfor_team, details.blufor_team):
                layers[faction].add(layer)
            seen.append((date[:10], f"{details.opfor_team} vs {details.blufor_team}"))
        if len({teams for _, teams in seen}) > 1:
            changed.append(f"{key}: " + ", ".join(f"{d} {t}" for d, t in seen))

    print(f"{len(by_layer)} layers, {skipped} file names skipped")
    print(f"\n{len(layers)} factions (layers, example):")
    for faction, on in sorted(layers.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        print(f"  {faction:16} {len(on):4}  {min(on)}")
    print(f"\n{len(changed)} layers whose factions changed (oldest, newest):")
    for line in changed:
        print(f"  {line}")
    print(f"\n{len(unreadable)} unreadable:")
    for line in unreadable:
        print(f"  {line}")


if __name__ == "__main__":
    main()
