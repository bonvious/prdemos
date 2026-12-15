"""Spike: is a Kill's ticket always the very next message?

Usage: uv run python scripts/spikes/kill_ticket_order.py DEMO...

The ledger pairs a Tickets message with a Kill only when the Kill is the
message right before it. For every Kill with a known victim, sorts what
comes next:
- tickets, victim's team: the pairing the ledger relies on;
- tickets, other team;
- other message: anything else written between the Kill and a ticket;
- end of frame: the Kill is the frame's last message.
For Kills not followed by their team's ticket, also looks for one of the
victim's team later in the same frame.
"""

import sys
from collections import Counter

import prdemos as prd


def main() -> None:
    for path in sys.argv[1:]:
        state = prd.GameState(prd.read(path))
        after: Counter[str] = Counter()
        later_in_frame = 0
        for messages in state.advance():
            for i, m in enumerate(messages):
                if not isinstance(m, prd.Kill):
                    continue
                victim = state.player(m.victim)
                if victim is None:
                    continue
                team = victim.state.team
                nxt = messages[i + 1] if i + 1 < len(messages) else None
                if nxt is None:
                    after["end of frame"] += 1
                elif isinstance(nxt, prd.Tickets):
                    after[
                        "tickets, victim's team"
                        if nxt.team == team
                        else "tickets, other team"
                    ] += 1
                    if nxt.team == team:
                        continue
                else:
                    after[f"other message: {type(nxt).__name__}"] += 1
                if any(
                    isinstance(x, prd.Tickets) and x.team == team
                    for x in messages[i + 2 :]
                ):
                    later_in_frame += 1
        print(f"{path[-60:]}\n  after a Kill: {dict(after.most_common())}")
        print(f"  victim's team ticket later in the same frame: {later_in_frame}")


if __name__ == "__main__":
    main()
