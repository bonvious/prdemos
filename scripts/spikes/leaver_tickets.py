"""Spike: does leaving cost a ticket, and does the ledger explain it?

Usage: uv run python scripts/spikes/leaver_tickets.py DEMO...

For every player who leaves, takes their health at the end of the frame
before (alive, wounded, no soldier) and checks for a Tickets loss of their
team within one frame, and for an Unexplained -1 of their team within one
frame in the ledger. Unexplained -1s next to alive leavers would mean the
ledger misses deaths by disconnect.
"""

import sys
from collections import Counter

import prdemos as prd
from prdemos.tickets import Unexplained, ledger

WINDOW = 1


def status(health: int) -> str:
    if health > 0:
        return "alive"
    return "wounded" if health == -2 else "no soldier"


def main() -> None:
    for path in sys.argv[1:]:
        messages = list(prd.read(path))
        state = prd.GameState(messages)
        health: dict[str, int] = {}
        team_of: dict[str, int] = {}
        leavers: list[tuple[int, str, int]] = []  # frame, status, team
        losses: set[tuple[int, int]] = set()  # frame, team
        remaining: dict[int, int] = {}
        for step in state.advance():
            for m in step:
                if isinstance(m, prd.Tickets):
                    if m.tickets < remaining.get(m.team, m.tickets + 1):
                        losses.add((state.frame, m.team))
                    remaining[m.team] = m.tickets
            now = {p.nick for p in state.players}
            leavers += [
                (state.frame, status(h), team_of[n])
                for n, h in health.items()
                if n not in now
            ]
            health = {p.nick: p.state.health for p in state.players}
            team_of = {p.nick: p.state.team for p in state.players}
        unexplained = {
            (e.frame, e.team)
            for e in ledger(messages).entries
            if isinstance(e, Unexplained) and e.delta == -1
        }
        counts: Counter[tuple[str, str]] = Counter()
        for frame, s, team in leavers:
            near = {(f, team) for f in range(frame - WINDOW, frame + WINDOW + 1)}
            counts[s, "loss near"] += bool(near & losses)
            counts[s, "unexplained -1 near"] += bool(near & unexplained)
            counts[s, "total"] += 1
        print(f"{path[-60:]}\n  unexplained -1 in ledger: {len(unexplained)}")
        for s in ("alive", "wounded", "no soldier"):
            print(
                f"  {s}: {counts[s, 'total']} left, {counts[s, 'loss near']} with"
                f" a loss near, {counts[s, 'unexplained -1 near']} with an"
                " unexplained -1 near"
            )


if __name__ == "__main__":
    main()
