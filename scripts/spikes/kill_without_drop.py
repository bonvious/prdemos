"""Spike: does every ticketed Kill have a status drop of its victim near it?

Usage: uv run python scripts/spikes/kill_without_drop.py DEMO...

The matcher pairs a Kill's ticket with the victim's status drop (alive to
wounded or dead) within one frame. For each Kill reading without one,
prints the victim's nearest drop within 10 frames (offset in frames) and
the victim's health at the end of the Kill's frame, the same offset for
all kills (how far health lags or leads its ticket), plus a few examples
in game clock time to watch in the demo.

Game clock = round_length - (demo time - briefing_time).
"""

import sys
from collections import Counter

import prdemos as prd
import prdemos.tickets as t
from prdemos.tickets import ledger

WIDE = 10  # frames searched for the nearest drop
EXAMPLES = 5


def clock(details: prd.ServerDetails, time: float) -> str:
    left = int(details.round_length - (time - details.briefing_time))
    return f"{left // 3600}:{left % 3600 // 60:02}:{left % 60:02}"


def main() -> None:
    for path in sys.argv[1:]:
        messages = list(prd.read(path))
        details = next(m for m in messages if isinstance(m, prd.ServerDetails))
        capture = t._capture(prd.GameState(messages))
        entries = ledger(messages).entries
        drops = t._Drops(capture.drops)
        by_name: dict[str, list[t._StatusDrop]] = {}
        for d in capture.drops:
            by_name.setdefault(d.player.name, []).append(d)
        kills = [(r, r.kill) for r in capture.tickets if r.kill is not None]
        missing = [
            (r, k)
            for r, k in kills
            if t._victim_drop(k.victim.name, r.frame, drops) is None
        ]
        offsets: Counter[str] = Counter()
        health: Counter[int] = Counter()
        nearest: list[str] = []
        for r, k in missing:
            victim = k.victim
            health[victim.health] += 1
            near = [
                d.frame - r.frame
                for d in by_name.get(victim.name, ())
                if abs(d.frame - r.frame) <= WIDE
            ]
            nearest.append(
                f"{min(near, key=abs):+d}" if near else f"none within {WIDE}"
            )
            offsets[nearest[-1]] += 1
        print(
            f"{path[-60:]}\n  ticketed kills {len(kills)}, no drop within 1: {len(missing)}"
        )
        print(f"  nearest drop offset: {dict(offsets.most_common())}")
        spread: Counter[str] = Counter()
        for r, k in kills:
            near = [
                d.frame - r.frame
                for d in by_name.get(k.victim.name, ())
                if abs(d.frame - r.frame) <= WIDE
            ]
            spread[f"{min(near, key=abs):+d}" if near else f"none within {WIDE}"] += 1
        print(f"  all kills, victim's nearest drop: {dict(sorted(spread.items()))}")
        print(f"  victim health at end of Kill frame: {dict(health.most_common())}")
        for (r, k), offset in list(zip(missing, nearest, strict=True))[:EXAMPLES]:
            v = k.victim
            print(
                f"    {clock(details, r.time)} frame {r.frame}: {v.name!r}"
                f" team {v.team}, health {v.health}, nearest drop {offset}"
            )
            for e in entries:
                who = getattr(e, "victim", None)
                if (
                    who is not None
                    and who.name == v.name
                    and r.frame - 300 <= e.frame <= r.frame
                ):
                    print(
                        f"      ledger frame {e.frame} ({e.frame - r.frame:+d}):"
                        f" {type(e).__name__} {e.delta}"
                        f" attacker {getattr(getattr(e, 'attacker', None), 'name', None)!r}"
                    )
            for d in by_name.get(v.name, ()):
                if r.frame - 300 <= d.frame <= r.frame:
                    print(
                        f"      drop frame {d.frame} ({d.frame - r.frame:+d}):"
                        f" {d.before} -> {d.after}, vehicle {d.player.vehicle}"
                    )


if __name__ == "__main__":
    main()
