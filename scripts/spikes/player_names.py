"""Spike: how player names look in demos, and whether a tag change splits a person.

Usage: uv run python scripts/spikes/player_names.py DEMO...

Counts names that start with a space, contain a space (tag and name) or
have none, and looks for the same person under two names in one round:
- same hash, different name (when the server writes hashes);
- same part after the last space, different full name (a tag change).
"""

import sys
from collections import defaultdict

import prdemos as prd


def main() -> None:
    for path in sys.argv[1:]:
        hashes: dict[str, set[str]] = defaultdict(set)
        seen: dict[str, None] = {}  # every name as written, in order of first join
        for m in prd.read(path):
            if isinstance(m, prd.PlayerAdd):
                for r in m.players:
                    seen[r.ign] = None
                    if r.hash:
                        hashes[r.hash].add(r.ign)
        names = list(seen)
        leading = sum(n.startswith(" ") for n in names)
        spaced = sum(" " in n.strip() for n in names)
        print(
            f"{path[-60:]}\n  names {len(names)}: leading space {leading},"
            f" tag and name {spaced}, one word {len(names) - spaced}"
        )
        by_nick: dict[str, set[str]] = defaultdict(set)
        for n in names:
            by_nick[n.split()[-1]].add(n)
        print(
            f"  same hash, several names: {[s for s in hashes.values() if len(s) > 1]}"
        )
        print(
            f"  same nick, several names: {[s for s in by_nick.values() if len(s) > 1]}"
        )
        print(f"  examples: {names[:8]}")


if __name__ == "__main__":
    main()
