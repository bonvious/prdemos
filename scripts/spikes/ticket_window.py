"""Spike: show the messages around a ledger entry with a given delta.

Usage: uv run python scripts/spikes/ticket_window.py DEMO DELTA [FRAMES]

Prints every non-state message in the FRAMES frames (default 2) before and
after each Unexplained entry whose delta is DELTA, with tickets of both teams.
"""

import sys
from pathlib import Path

import prdemos as prd
from prdemos.tickets import Unexplained, ledger

QUIET = (
    prd.PlayerUpdate,
    prd.VehicleUpdate,
    prd.ProjectileUpdate,
    prd.ProjectileAdd,
    prd.ProjectileRemove,
)


def main() -> None:
    demo, delta = Path(sys.argv[1]), int(sys.argv[2])
    span = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    frames = {
        e.frame
        for e in ledger(demo).entries
        if isinstance(e, Unexplained) and e.delta == delta
    }
    state = prd.GameState(prd.read(demo))
    for messages in state.advance():
        if not any(abs(state.frame - f) <= span for f in frames):
            continue
        mark = " <==" if state.frame in frames else ""
        print(f"-- frame {state.frame} t={state.time:.1f}{mark}")
        for m in messages:
            if isinstance(m, QUIET):
                continue
            if isinstance(m, prd.Kill):
                v, a = state.player(m.victim), state.player(m.attacker)
                print(
                    f"   Kill {a and a.state.name} -> {v and v.state.name} (team {v and v.state.team}) {m.weapon}"
                )
            else:
                print("  ", repr(m)[:120])


if __name__ == "__main__":
    main()
