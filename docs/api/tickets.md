# tickets (in development)

## ledger

```python
from prdemos import tickets

for entry in tickets.ledger("tracker.PRdemo").entries:
    match entry:
        case tickets.Down(victim=v, attacker=a, weapon=w):
            print(entry.time, v.nick, "down by", a.nick if a else "?", w)
        case tickets.Death(victim=v, disconnected=True):
            print(entry.time, v.nick, "left")
        case tickets.Unexplained(delta=d, candidates=c):
            print(entry.time, "team", entry.team, d, [p.nick for p in c])
```

`tickets.ledger(demo)` reads a whole round and returns a frozen `Ledger`, one entry per explained ticket change. `demo` is a path to a `.PRdemo` file or a stream of messages. It is eager: one pass over the round, nothing streamed. Game rules behind it: `docs/tickets.md`.

The ledger holds facts only. Summing by team, squad or player, and choosing who gets credit, is up to the caller.

## Entries

Every entry has `frame`, `time` (seconds since the first message, staging included), `team` (1 or 2), `delta` (signed, negative for a loss) and `remaining` (the team's tickets after it, clamped at 0). Players in entries are `PlayerState`s as of the event, so team and squad are those at that moment.

| Entry | Fields | Meaning |
| --- | --- | --- |
| `Down` | `victim`, `attacker`, `weapon`, `revivable` | a soldier going down. `attacker` and `weapon` come from the `Kill`, `None` without one. `revivable` is False when killed outright |
| `Death` | `victim`, `downer`, `disconnected` | a soldier gone for good. `downer` is the attacker of their `Down`, if known. A leaver has `disconnected=True` and the victim as of the frame before leaving |
| `Bleed` | - | drift on top of a traced ticket, once bleed is possible |
| `Unexplained` | `candidates` | a change no cause was traced to, with the players it may be |

An outright death gives a `Down(revivable=False)` and a `Death` in the same frame. A player who leaves while up gives a `Death` with no `Down` before it.

## How a ticket is traced

- Every `Tickets` message yields entries that add up to its delta. The tracker writes the remaining count only, so bleed since the team's previous message folds into it.
- Each soldier status change that costs a ticket waits for one: up to down, up to dead (two tickets), down to dead, and leaving while up or down. The ticket comes in the change's frame or up to 2 frames later; a change still unpaid after that yields nothing.
- A ticket right after a `Kill` is that victim's `Down`.
- The team's other -1 tickets of a frame pair with its waiting changes when the counts match one to one; every -1 is interchangeable, so which ticket goes to whom does not matter. When the counts differ, nothing is guessed: each ticket is `Unexplained` with the waiting players as candidates, and those changes are never paired alone afterwards.
- A ticket is final at the end of its frame, so entries come in ticket order (frame, then message) without sorting.
- After a team reaches 0 tickets, the game plays on for about 5 s without taking any. Downs and deaths in that time get no ticket, so they yield no entry.

## Not traced yet

- Vehicle losses, flag captures and other mode-specific changes are `Unexplained`.
- Whether a team bleeds is not checked against flags yet: drift is `Bleed` whenever 10 minutes of the round have passed. In that time a lone loss larger than 1 also counts as a soldier ticket plus drift, so a vehicle loss in the same frame as soldier tickets makes them `Unexplained`.
- A down written with health 0 reads as dead, so its later death ticket is `Unexplained`.
