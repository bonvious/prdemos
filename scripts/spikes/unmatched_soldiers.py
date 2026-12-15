"""Spike: why some soldier tickets (-1) stay Unexplained.

Superseded by same_frame_deaths.py: this one does not filter by team or skip
deaths already matched, so its "wounded -> 0" counts are too high.

Usage: uv run python scripts/spikes/unmatched_soldiers.py DEMO...

For each demo prints:
- offsets (drop frame minus ticket frame) of matched final deaths, to see
  whether health drops come before or after the ticket;
- for each unexplained -1, what is near it within 3 frames: a Kill of that
  team not directly before the ticket, a downed player's drop to 0 further
  than one frame away, or a drop to 0 of a player never downed.
"""

import sys
from collections import Counter
from pathlib import Path

import prdemos as prd
from prdemos import tickets as t

NEAR = 3


def main() -> None:
    for name in sys.argv[1:]:
        demo = Path(name)
        cap = t._capture(prd.GameState(prd.read(demo)))
        entries = t._match(cap)
        drops_by_frame: dict[int, list[t._StatusDrop]] = {}
        for d in cap.drops:
            drops_by_frame.setdefault(d.frame, []).append(d)

        kills: dict[
            int, list[tuple[int | None, bool]]
        ] = {}  # frame -> (victim team, adjacent to Tickets)
        state = prd.GameState(prd.read(demo))
        for messages in state.advance():
            for i, m in enumerate(messages):
                if isinstance(m, prd.Kill):
                    v = state.player(m.victim)
                    nxt = messages[i + 1] if i + 1 < len(messages) else None
                    kills.setdefault(state.frame, []).append(
                        (v.state.team if v else None, isinstance(nxt, prd.Tickets))
                    )

        offsets = Counter()
        why = Counter()
        for e in entries:
            if isinstance(e, t.Death):
                near = [
                    d.frame - e.frame
                    for f in range(e.frame - NEAR, e.frame + NEAR + 1)
                    for d in drops_by_frame.get(f, [])
                    if d.after == 0 and d.before == t.WOUNDED
                ]
                offsets[min(near, key=abs) if near else None] += 1
            if isinstance(e, t.Unexplained) and e.delta == -1 and not e.candidates:
                frames = range(e.frame - NEAR, e.frame + NEAR + 1)
                loose_kill = [
                    f - e.frame
                    for f in frames
                    for team, adj in kills.get(f, [])
                    if team == e.team and not adj
                ]
                far_death = [
                    f - e.frame
                    for f in frames
                    for d in drops_by_frame.get(f, [])
                    if d.after == 0 and d.before == t.WOUNDED
                ]
                fresh_zero = [
                    f - e.frame
                    for f in frames
                    for d in drops_by_frame.get(f, [])
                    if d.after == 0 and d.before not in {t.WOUNDED, None}
                ]
                if loose_kill:
                    why[
                        f"Kill not next to its Tickets, at {min(loose_kill, key=abs):+d}"
                    ] += 1
                elif far_death:
                    why[f"wounded -> 0 at {min(far_death, key=abs):+d}"] += 1
                elif fresh_zero:
                    why[
                        f"healthy -> 0, never downed, at {min(fresh_zero, key=abs):+d}"
                    ] += 1
                else:
                    why["nothing near"] += 1
        print(demo.name[:60])
        print(
            "  matched deaths, drop offset:",
            sorted(offsets.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)),
        )
        for k, v in why.most_common():
            print(f"  {v:4d}  {k}")


if __name__ == "__main__":
    main()
