"""Spike: why a lone -1 stays Unexplained when someone went wounded -> 0 next to it.

Usage: uv run python scripts/spikes/same_frame_deaths.py DEMO...

For each Unexplained -1 without candidates, looks at every wounded -> 0 health
change within one frame of the ticket and sorts it by why the matcher skipped
it:
- other team: the player is on the other team;
- no ticketed down: the player had no Down entry before, so the matcher never
  knew they were wounded;
- already matched: a Death entry for that player sits within one frame;
- unexplained skip: none of the above, a matcher bug.

With no wounded -> 0 near, checks for a down with no Kill message: a player
of the team going from alive to wounded or 0 within one frame, not claimed by
a Down entry. The tracker writes no Kill when the attacker is unknown
(realitytracker.py onPlayerKilled), but the game still takes the ticket.

Finding (2026-12-14, PRTA Falcon 2020, Alliance Yamalia 2026, U777 Burning
Sands 2024): most "unexplained skip" players went wounded with no Down entry,
from a down with no Kill message, so the matcher never knew they were down.

Players are joined to entries by name, good enough within one round.
"""

import sys
from collections import Counter
from pathlib import Path

import prdemos as prd
from prdemos import tickets as t

NEAR = 1


class _RecordingKeys(t._Keys):
    last: "_RecordingKeys | None" = None

    def __init__(self) -> None:
        super().__init__()
        _RecordingKeys.last = self


def classify(demo: Path) -> Counter[str]:
    t._Keys = _RecordingKeys
    cap = t._capture(prd.GameState(prd.read(demo)))
    keys = _RecordingKeys.last
    assert keys is not None
    entries = t._match(cap)

    downs = [e for e in entries if isinstance(e, t.Down)]
    deaths = [e for e in entries if isinstance(e, t.Death)]
    why: Counter[str] = Counter()
    for e in entries:
        if not (isinstance(e, t.Unexplained) and e.delta == -1 and not e.candidates):
            continue
        near = [
            d
            for d in cap.drops
            if d.after == 0
            and d.before == t.WOUNDED
            and abs(d.frame - e.frame) <= NEAR
        ]
        if not near:
            silent = [
                d
                for d in cap.drops
                if abs(d.frame - e.frame) <= NEAR
                and d.before not in {t.WOUNDED, None}
                and keys.players[d.key].team == e.team
                and not any(
                    x.victim.name == keys.players[d.key].name
                    and abs(x.frame - d.frame) <= NEAR
                    for x in downs
                )
            ]
            if silent:
                why["no wounded -> 0; a down with no Kill message"] += 1
            else:
                why["no wounded -> 0, no down with no Kill"] += 1
            continue
        labels = set()
        for d in near:
            p = keys.players[d.key]
            if p.team != e.team:
                labels.add("other team")
            elif not any(x.victim.name == p.name and x.frame <= d.frame for x in downs):
                labels.add("no ticketed down")
            elif any(
                x.victim.name == p.name and abs(x.frame - d.frame) <= NEAR
                for x in deaths
            ):
                labels.add("already matched")
            else:
                labels.add("unexplained skip")
        why[" + ".join(sorted(labels))] += 1
    return why


def main() -> None:
    for name in sys.argv[1:]:
        demo = Path(name)
        print(demo.name[:60])
        for k, v in classify(demo).most_common():
            print(f"  {v:4d}  {k}")


if __name__ == "__main__":
    main()
