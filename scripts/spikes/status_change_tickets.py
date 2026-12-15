"""Spike: do soldier status changes pair with -1 tickets locally?

Usage: uv run python scripts/spikes/status_change_tickets.py \
    [--cases FILE] DEMO...

Status is `PlayerState.status` (up, down, dead, disconnected), compared per
nick against the previous frame. Costly changes per team: up to down, up to
dead, down to dead, and leaving while up or down. Each -1 Tickets message
is paired greedily with the nearest unclaimed costly change of its team
within HORIZON frames. Prints per demo the offset (change frame minus ticket
frame) per kind, what stays unpaired on both sides, losses bigger than 1
(vehicles, flags; left out here) and the seconds the run took. With
--cases, writes moments to check by eye as TSV: late down to dead pairs,
unpaired changes and unpaired tickets, with the game clock as the viewer
shows it (round length plus briefing minus elapsed time).

An insta death (up to dead) costs two tickets: the first run, one change
each, left 78, 141 and 138 tickets unpaired, against 87, 142 and 140 insta
deaths. Counted twice, as below.

Findings (2026-12-14, PRTA Falcon 2020, Alliance Yamalia 2026, U777 Burning
Sands 2024; -1 tickets 696 / 1627 / 881; status then read from the raw
alive flag and health, as `Status` now does):
- Unpaired -1 tickets: 1, 0, 1. The ledger leaves 26, 14, 30 Unexplained.
- Every pair is in the ticket's own frame, except down to dead: the change
  is one frame before the ticket in 9, 42, 23 cases and two frames before
  once (PRTA). No pair needs more than 2 frames.
- Leaving while up or down pairs at offset 0 like any death.
- Unpaired changes (no ticket): mostly up to down, 26, 4, 9; not checked
  further. Bigger losses (vehicles, flags, maybe merged -1s) are not
  covered here.
"""

import argparse
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import prdemos as prd

HORIZON = 20
S = prd.Status
COSTLY = {
    (S.UP, S.DOWN),
    (S.UP, S.DEAD),
    (S.DOWN, S.DEAD),
    (S.UP, S.DISCONNECTED),
    (S.DOWN, S.DISCONNECTED),
}


@dataclass(frozen=True, slots=True)
class Change:
    """A costly status change of one player."""

    frame: int
    time: float
    team: int
    kind: str
    nick: str


@dataclass(frozen=True, slots=True)
class Loss:
    """A -1 Tickets message."""

    frame: int
    time: float
    team: int
    after_kill: bool  # the message right before the Tickets is a Kill


@dataclass(frozen=True, slots=True)
class Run:
    """What one demo gave."""

    changes: list[Change]
    losses: list[Loss]
    big: Counter[int]
    clock_zero: int  # round length plus briefing, seconds


def collect(path: Path) -> Run:
    state = prd.GameState(prd.read(path))
    before: dict[str, prd.Status] = {}
    remaining: dict[int, int] = {}
    changes: list[Change] = []
    losses: list[Loss] = []
    big: Counter[int] = Counter()
    clock_zero = 0
    for step in state.advance():
        previous: prd.Message | None = None
        for m in step:
            match m:
                case prd.ServerDetails():
                    clock_zero = m.round_length + m.briefing_time
                case prd.Tickets():
                    old = remaining.get(m.team, m.tickets)
                    remaining[m.team] = m.tickets
                    if m.tickets - old == -1:
                        losses.append(
                            Loss(
                                state.frame,
                                state.time,
                                m.team,
                                isinstance(previous, prd.Kill),
                            )
                        )
                    elif m.tickets < old:
                        big[m.tickets - old] += 1
            previous = m
        for p in state.everyone:
            now = p.state.status
            was = before.get(p.nick, S.DEAD)
            before[p.nick] = now
            if (was, now) not in COSTLY:
                continue
            c = Change(state.frame, state.time, p.state.team, f"{was}>{now}", p.nick)
            changes.append(c)
            if (was, now) == (S.UP, S.DEAD):  # down and death at once
                changes.append(Change(c.frame, c.time, c.team, f"{c.kind} 2nd", c.nick))
    return Run(changes, losses, big, clock_zero)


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


def clock(zero: int, elapsed: float) -> str:
    """The game clock as the viewer shows it."""
    left = int(zero - elapsed)
    return f"{left // 3600}:{left // 60 % 60:02d}:{left % 60:02d}"


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--cases", type=Path)
    args.add_argument("demos", nargs="+", type=Path)
    a = args.parse_args()
    rows: list[str] = []
    for path in a.demos:
        start = time.perf_counter()
        run = collect(path)
        seconds = time.perf_counter() - start
        pairs, lone_t, lone_c = pair(run.changes, run.losses)
        mb = path.stat().st_size / 1e6
        print(f"{path.parent.name}/{path.name[-40:]}")
        print(f"  {seconds:.1f} s, {mb:.1f} MB, -1 tickets {len(run.losses)}")
        offsets: dict[str, Counter[int]] = {}
        for t, c in pairs:
            offsets.setdefault(c.kind, Counter())[c.frame - t.frame] += 1
        for kind, cnt in sorted(offsets.items()):
            print(f"  paired {kind}: offsets {dict(sorted(cnt.items()))}")
        print(
            f"  unpaired tickets {len(lone_t)}, changes {dict(Counter(c.kind for c in lone_c))}"
        )
        print(f"  bigger losses: {sum(run.big.values())}")
        demo = f"{path.parent.name}/{path.name}"
        for t, c in pairs:
            if c.frame != t.frame:
                rows.append(
                    f"{demo}\t{clock(run.clock_zero, c.time)}\t{c.nick}"
                    f"\t{c.team}\tlate ticket {t.frame - c.frame} frames, {c.kind}"
                )
        rows.extend(
            f"{demo}\t{clock(run.clock_zero, c.time)}\t{c.nick}"
            f"\t{c.team}\tno ticket, {c.kind}"
            for c in lone_c
        )
        rows.extend(
            f"{demo}\t{clock(run.clock_zero, t.time)}\t\t{t.team}"
            f"\tticket without change, after Kill {t.after_kill}"
            for t in lone_t
        )
    if a.cases:
        a.cases.write_text("demo\tclock\tnick\tteam\twhat\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    main()
