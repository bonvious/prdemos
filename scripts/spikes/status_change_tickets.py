"""Spike: do soldier status changes pair with -1 tickets locally?

Usage: uv run python scripts/spikes/status_change_tickets.py DEMO...

Status comes from the tracker's alive flag plus health, kept per slot from
the raw PlayerUpdate records (GameState drops the flag): alive when
`is_alive`, else wounded at health -2, else dead. Costly changes per team:
alive to wounded, alive to dead, wounded to dead, and leaving while alive
or wounded. Each -1 Tickets message is paired greedily with the nearest
unclaimed costly change of its team within HORIZON frames. Prints the
offset (change frame minus ticket frame) per kind, what stays unpaired on
both sides, and losses bigger than 1 (vehicles, flags), left out here.

An outright death (alive to dead) costs two tickets: the first run, one
change each, left 78, 141 and 138 tickets unpaired, against 87, 142 and 140
outright deaths. Counted twice, as below.

Findings (2026-12-14, PRTA Falcon 2020, Alliance Yamalia 2026, U777 Burning
Sands 2024; -1 tickets 696 / 1627 / 881):
- Unpaired -1 tickets: 1, 0, 1. The ledger leaves 26, 14, 30 Unexplained.
- Every pair is in the ticket's own frame, except true deaths (wounded to
  dead): the change is one frame before the ticket in 9, 42, 23 cases and
  two frames before once (PRTA). No pair needs more than 2 frames.
- Leaving alive or wounded pairs at offset 0 like any death.
- Unpaired changes (no ticket): mostly alive to wounded, 26, 4, 9; Kills
  that cost nothing, not checked further. Bigger losses (vehicles, flags,
  maybe merged -1s) are not covered here.
"""

import sys
from collections import Counter
from dataclasses import dataclass

import prdemos as prd

HORIZON = 20


@dataclass(frozen=True, slots=True)
class Change:
    """A costly status change of one player."""

    frame: int
    team: int
    kind: str


@dataclass(frozen=True, slots=True)
class Loss:
    """A -1 Tickets message."""

    frame: int
    team: int
    after_kill: bool  # the message right before the Tickets is a Kill


def status(*, alive: bool, health: int) -> str:
    if alive:
        return "alive"
    return "wounded" if health == -2 else "dead"


COSTLY = {
    ("alive", "wounded"),
    ("alive", "dead"),
    ("wounded", "dead"),
}


def collect(path: str) -> tuple[list[Change], list[Loss], Counter[int]]:
    state = prd.GameState(prd.read(path))
    alive: dict[int, bool] = {}
    health: dict[int, int] = {}
    team: dict[int, int] = {}
    remaining: dict[int, int] = {}
    changes: list[Change] = []
    losses: list[Loss] = []
    big: Counter[int] = Counter()
    for step in state.advance():
        before = {s: status(alive=alive[s], health=health[s]) for s in alive}
        left: list[int] = []
        previous: prd.Message | None = None
        for m in step:
            match m:
                case prd.PlayerAdd():
                    for a in m.players:
                        alive[a.id], health[a.id] = False, 0
                        before[a.id] = "dead"
                case prd.PlayerRemove():
                    left.append(m.id)
                case prd.PlayerUpdate():
                    for r in m.players:
                        if r.is_alive is not None:
                            alive[r.id] = r.is_alive
                        if r.health is not None:
                            health[r.id] = r.health
                case prd.Tickets():
                    old = remaining.get(m.team, m.tickets)
                    remaining[m.team] = m.tickets
                    if m.tickets - old == -1:
                        losses.append(
                            Loss(state.frame, m.team, isinstance(previous, prd.Kill))
                        )
                    elif m.tickets < old:
                        big[m.tickets - old] += 1
            previous = m
        for s in left:
            if before.get(s) in ("alive", "wounded") and s in team:
                changes.append(Change(state.frame, team[s], f"leave {before[s]}"))
            alive.pop(s, None)
            health.pop(s, None)
        team = {p.state.id: p.state.team for p in state.players}
        for s, was in before.items():
            if (
                s in alive
                and (was, now := status(alive=alive[s], health=health[s])) in COSTLY
            ):
                changes.append(Change(state.frame, team.get(s, 0), f"{was}>{now}"))
                if (was, now) == ("alive", "dead"):  # down and death at once
                    changes.append(
                        Change(state.frame, team.get(s, 0), "alive>dead 2nd")
                    )
    return changes, losses, big


def pair(
    changes: list[Change], losses: list[Loss]
) -> tuple[list[tuple[Loss, Change]], list[Loss], list[Change]]:
    candidates = sorted(
        (abs(c.frame - t.frame), i, j)
        for i, t in enumerate(losses)
        for j, c in enumerate(changes)
        if c.team == t.team and abs(c.frame - t.frame) <= HORIZON
    )
    used_t: set[int] = set()
    used_c: set[int] = set()
    pairs: list[tuple[Loss, Change]] = []
    for _, i, j in candidates:
        if i not in used_t and j not in used_c:
            used_t.add(i)
            used_c.add(j)
            pairs.append((losses[i], changes[j]))
    return (
        pairs,
        [t for i, t in enumerate(losses) if i not in used_t],
        [c for j, c in enumerate(changes) if j not in used_c],
    )


def main() -> None:
    for path in sys.argv[1:]:
        changes, losses, big = collect(path)
        pairs, lone_t, lone_c = pair(changes, losses)
        print(
            f"{path[-60:]}\n  -1 tickets {len(losses)}, costly changes {len(changes)}"
        )
        print(f"  changes by kind: {dict(Counter(c.kind for c in changes))}")
        offsets: dict[str, Counter[int]] = {}
        for t, c in pairs:
            offsets.setdefault(c.kind, Counter())[c.frame - t.frame] += 1
        for kind, cnt in sorted(offsets.items()):
            print(f"  paired {kind}: offsets {dict(sorted(cnt.items()))}")
        print(
            f"  unpaired tickets {len(lone_t)}"
            f" (after a Kill {sum(t.after_kill for t in lone_t)})"
        )
        print(f"  unpaired changes: {dict(Counter(c.kind for c in lone_c))}")
        print(f"  losses bigger than 1 (left out): {dict(sorted(big.items()))}")


if __name__ == "__main__":
    main()
