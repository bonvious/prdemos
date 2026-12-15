"""Spike: who is inside a vehicle when its VehicleDestroyed is written?

Usage: uv run python scripts/spikes/vehicle_occupants.py DEMO...

Tracks seats from raw PlayerUpdate vehicle fields, in message order. For each
VehicleDestroyed: who is still seated at the message, who got out in the
2 frames before it (an exit written before the destruction), and of those
inside, who is out after the frame's updates. Also: seat numbers seen per
vehicle, seat-0 holders per vehicle, vehicle ids seated without a
VehicleAdd, wreck health (-1) before a VehicleDestroyed, and vehicle team
changes.

Game code: a seat's number is `getPositionInVehicle` (`realityvehicles.py:877`):
0 for the root object (driver or pilot), 1 for a gun, cupola or UAV, 2 for
any other seat, so it is a seat kind, not an index.

Findings (2026-12-15, Alliance Saaremaa 2025-02-13, Omaha Beach 2025-03-03,
Burning Sands 2024-12-22): everyone inside a costed vehicle at its
VehicleDestroyed (33, 5 and 51 players) is still seated at the message and out
after the frame's updates; no one got out of a costed vehicle in the 2 frames
before. The only early exits are parachutes (90 on Omaha), which free
themselves on landing. A wreck health (-1) before the message only on free
vehicles (5 on Saaremaa). No vehicle changed team. No seat in a vehicle never
added. Seat numbers 0, 1 and 2 only. Costed losses and their ticket: 23, 10
and 57 at the table cost; Saaremaa has 4 bigger than the table (-5 for -2
twice, -15 and -24 for -5), Burning Sands 2 with no ticket in the frame.
"""

import sys
from collections import Counter

import prdemos as prd

NEAR = 2


def main() -> None:
    for path in sys.argv[1:]:
        added: dict[int, str] = {}
        seat_of: dict[int, tuple[int, int]] = {}  # player slot -> (vehicle, seat)
        exits: list[tuple[int, int, int]] = []  # (frame, slot, vehicle)
        health: dict[int, int] = {}
        team: dict[int, int] = {}
        team_changes = 0
        frame = 0
        c: Counter[str] = Counter()
        seats: Counter[int] = Counter()
        drivers: dict[int, set[int]] = {}
        watching: list[tuple[int, int, set[int]]] = []  # (frame, vid, inside)
        remaining: dict[int, int] = {}
        costed_open: list[tuple[int, int]] = []  # (vid, cost) waiting for a ticket
        for m in prd.read(path):
            match m:
                case prd.Tickets(team=t, tickets=n):
                    delta = n - remaining.get(t, n)
                    remaining[t] = n
                    for i, (vid, cost) in enumerate(costed_open):
                        if team.get(vid) == t:
                            c[
                                "costed: ticket "
                                + (
                                    "as table"
                                    if delta == cost
                                    else f"{delta} vs {cost}"
                                )
                            ] += 1
                            del costed_open[i]
                            break
                case prd.Ticks():
                    c["costed: no ticket in frame"] += len(costed_open)
                    costed_open = []
                    for _, vid, inside in watching:
                        still = {s for s in inside if seat_of.get(s, (-1, 0))[0] == vid}
                        c["inside at message"] += len(inside)
                        c["still seated after the frame"] += len(still)
                    watching = []
                    frame += 1
                case prd.VehicleAdd(id=vid, name=name):
                    added[vid] = name
                case prd.VehicleUpdate(vehicles=recs):
                    for r in recs:
                        if r.health is not None:
                            health[r.id] = r.health
                        if r.team is not None:
                            if r.id in team and team[r.id] != r.team:
                                team_changes += 1
                            team[r.id] = r.team
                case prd.PlayerRemove(id=slot):
                    seat_of.pop(slot, None)
                case prd.PlayerUpdate(players=recs):
                    for r in recs:
                        if r.vehicle is None:
                            continue
                        old = seat_of.pop(r.id, None)
                        if old is not None and old[0] != r.vehicle.id:
                            exits.append((frame, r.id, old[0]))
                        if r.vehicle.id >= 0:
                            vid = r.vehicle.id
                            n = r.vehicle.seat_number or 0
                            seat_of[r.id] = (vid, n)
                            seats[n] += 1
                            if vid not in added:
                                c["seated in a vehicle never added"] += 1
                            if n == 0:
                                drivers.setdefault(vid, set()).add(r.id)
                case prd.VehicleDestroyed(id=vid):
                    c["VehicleDestroyed"] += 1
                    cost = prd.ticket_cost(added.get(vid, ""))
                    kind = "costed" if cost else "free"
                    if cost:
                        costed_open.append((vid, cost))
                    if vid not in added:
                        c["destroyed, never added"] += 1
                    if health.get(vid) == -1:
                        c[f"{kind}: destroyed after wreck health"] += 1
                    inside = {s for s, (v, _) in seat_of.items() if v == vid}
                    if inside:
                        c[f"{kind}: destroyed with someone inside"] += 1
                    early = [
                        s for f, s, v in exits if v == vid and frame - NEAR <= f < frame
                    ]
                    c[f"{kind}: exits 1-2 frames before"] += len(early)
                    if early and kind == "free":
                        c[f"free early exit from {added.get(vid, '?')}"] += 1
                    watching.append((frame, vid, inside))
                case _:
                    pass
        print(path.split("/")[-1][-50:])
        for k, v in c.items():
            print(f"  {k}: {v}")
        print(f"  seat numbers: {dict(sorted(seats.items()))}")
        multi = sum(len(d) > 1 for d in drivers.values())
        print(f"  vehicles with seat 0: {len(drivers)}, with 2+ drivers: {multi}")
        print(f"  vehicle team changes: {team_changes}")


if __name__ == "__main__":
    main()
