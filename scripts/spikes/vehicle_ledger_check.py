"""Spike: the ledger's vehicle losses on real demos (slice 8 check).

Usage: uv run python scripts/spikes/vehicle_ledger_check.py DEMO...

Per demo: entries by cause; losses bigger than -1 left `Unexplained` in a
frame holding a `VehicleDestroyed` (expected 0); vehicle losses in
`uncharged`, with time (expected 0 before the round starts ending);
drift split off a vehicle ticket, with minutes since the briefing ended
(bleed starts 10 minutes in); and casualties without both a Down and a Death
in the loss frame (expected 0: everyone inside dies outright).
"""

import sys
from collections import Counter
from itertools import pairwise

import prdemos as prd
from prdemos.tickets import Death, Down, Unexplained, VehicleLoss, ledger


def main() -> None:
    for path in sys.argv[1:]:
        frame = 0
        destroyed_frames: set[int] = set()
        briefing = 0
        for m in prd.read(path):
            match m:
                case prd.ServerDetails(briefing_time=b):
                    briefing = b
                case prd.Ticks():
                    frame += 1
                case prd.VehicleDestroyed():
                    destroyed_frames.add(frame)
                case _:
                    pass
        result = ledger(path)
        print(path.split("/")[-1][-50:])
        print(f"  {dict(Counter(type(e.cause).__name__ for e in result.entries))}")
        big = [
            e
            for e in result.entries
            if isinstance(e.cause, Unexplained)
            and e.delta < -1
            and e.frame in destroyed_frames
        ]
        print(f"  unexplained < -1 in a VehicleDestroyed frame: {len(big)}")
        for u in result.uncharged:
            if isinstance(u.loss, VehicleLoss):
                v = u.loss.vehicle
                print(
                    f"  uncharged vehicle: {v.name} team {v.team} at {u.loss.time:.0f} s"
                )
        entries = result.entries
        for prev, e in pairwise(entries):
            if (
                isinstance(e.cause, VehicleLoss)
                and isinstance(prev.cause, Unexplained)
                and (prev.frame, prev.team) == (e.frame, e.team)
            ):
                minutes = (e.time - briefing) / 60
                print(
                    f"  drift {prev.delta} on {e.cause.vehicle.name} ({e.delta}),"
                    f" team {e.team}, {minutes:.1f} min in"
                )
        tolls: Counter[tuple[int, str, str]] = Counter()
        for e in entries:
            if isinstance(e.cause, Down | Death):
                tolls[(e.cause.frame, e.cause.victim.nick, type(e.cause).__name__)] += 1
        missing = 0
        for e in entries:
            if isinstance(e.cause, VehicleLoss):
                for p in e.cause.vehicle.occupants:
                    for kind in ("Down", "Death"):
                        if not tolls[(e.cause.frame, p.nick, kind)]:
                            missing += 1
        print(f"  casualty Down or Death missing in the loss frame: {missing}")


if __name__ == "__main__":
    main()
