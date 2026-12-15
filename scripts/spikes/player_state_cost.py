"""Spike: what a frozen player state, rebuilt on every change, costs.

Usage: uv run python scripts/spikes/player_state_cost.py DEMO...

Counts the PlayerUpdate records and those that change a field the player
state holds (the rest are position, ping and the like, which would not
rebuild it), times one rebuild by direct constructor call and by
`dataclasses.replace`, and compares the total with reading the demo.

Finding (2026-12-14, Alliance Yamalia 2026): 1,458,503 records, 43,086 of
them change a state field. A rebuild takes 1.61 us direct, 3.26 us with
`replace`: 0.07 s or 0.14 s a demo, against 7.4 s to read it. Negligible,
so the entity holding a frozen value (issue 2c, option D) costs nothing
that matters.
"""

import sys
import time
import timeit
from dataclasses import replace

import prdemos as prd

N = 200_000
FIELDS = (
    "team",
    "squad",
    "is_squad_leader",
    "health",
    "vehicle",
    "score",
    "teamwork_score",
    "kills",
    "deaths",
)


def main() -> None:
    state = prd.PlayerState(id=1, name="a", hash=None)
    direct = (
        timeit.timeit(
            lambda: prd.PlayerState(
                id=1, name="a", hash=None, team=1, squad=2, health=50, score=3
            ),
            number=N,
        )
        / N
    )
    via_replace = (
        timeit.timeit(lambda: replace(state, health=50, score=3), number=N) / N
    )
    print(f"rebuild: direct {direct * 1e6:.2f} us, replace {via_replace * 1e6:.2f} us")
    for path in sys.argv[1:]:
        start = time.perf_counter()
        messages = list(prd.read(path))
        read = time.perf_counter() - start
        records = [
            r for m in messages if isinstance(m, prd.PlayerUpdate) for r in m.players
        ]
        changing = sum(
            1 for r in records if any(getattr(r, f) is not None for f in FIELDS)
        )
        print(
            f"{path[-60:]}\n  records {len(records)}, changing a state field"
            f" {changing}, read {read:.1f} s, rebuilds {changing * direct:.2f} s"
            f" direct, {changing * via_replace:.2f} s replace"
        )


if __name__ == "__main__":
    main()
