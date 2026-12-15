"""Spike: where is the evidence of a ticket loss bigger than 1?

Usage: uv run python scripts/spikes/big_loss_evidence.py DEMO...

For every Tickets message losing more than 1, looks for a VehicleDestroyed
or FlagUpdate message in the same frame and up to 2 frames around it, and
records where the nearest one is: earlier in the same frame, later in the
same frame, or in another frame (offset = evidence frame minus ticket
frame). Losses with no such message nearby are counted by size.

Game code (decompiled PR Python): a vehicle's ticket comes from the
`VehicleDestroyed` handler in `realitygamemode.py`, the tracker's message
from its own handler for the same event (`realitytracker.py:708`). A flag's
ticket comes from `ControlPointChangedOwner` (`realityflags.py:48`), the
tracker's flag message from `ControlPointCaptured` and
`ControlPointNeutralized` (`realitytracker.py:911`). The order of handlers
for one event is not set in the Python, so it is measured here.

Findings (2026-12-15, Burning Sands 2026-12-06, Saaremaa Winter 2026-01-24,
Yamalia Summer 2026-09-05): every loss bigger than 1 has its evidence in
the same frame. Vehicles (-2, -5, -10; 135 losses): `VehicleDestroyed`
always before the Tickets. Flags (-30; 2 losses): `FlagUpdate` always
after it, since the ticket comes from `ControlPointChangedOwner`, which
fires before `ControlPointCaptured`. None without evidence. Each team's
first Tickets message is not counted (baseline from it, see backlog).
"""

import sys
from collections import Counter

import prdemos as prd

NEAR = 2


def main() -> None:
    for path in sys.argv[1:]:
        state = prd.GameState(prd.read(path))
        frames = list(state.advance())
        where: Counter[str] = Counter()
        lone: Counter[int] = Counter()
        remaining: dict[int, int] = {}
        for f, step in enumerate(frames):
            for i, m in enumerate(step):
                if not isinstance(m, prd.Tickets):
                    continue
                old = remaining.get(m.team, m.tickets)
                remaining[m.team] = m.tickets
                loss = old - m.tickets
                if loss <= 1:
                    continue
                found = ""
                for off in sorted(range(-NEAR, NEAR + 1), key=abs):
                    g = f + off
                    if not 0 <= g < len(frames):
                        continue
                    for j, e in enumerate(frames[g]):
                        if isinstance(e, prd.VehicleDestroyed | prd.FlagUpdate):
                            kind = type(e).__name__
                            if off:
                                found = f"{kind} frame {off:+d}"
                            else:
                                side = "before" if j < i else "after"
                                found = f"{kind} same frame, {side}"
                            break
                    if found:
                        break
                if found:
                    where[f"-{loss} {found}"] += 1
                else:
                    lone[loss] += 1
        print(path.split("/")[-1][-50:])
        for k, v in sorted(where.items()):
            print(f"  {k}: {v}")
        print(
            f"  no evidence within {NEAR} frames, by loss: {dict(sorted(lone.items()))}"
        )


if __name__ == "__main__":
    main()
