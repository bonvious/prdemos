# tickets (in development)

## ledger

```python
from prdemos import tickets

for entry in tickets.ledger("tracker.PRdemo").entries:
    match entry.cause:
        case tickets.Down(victim=v, attacker=a, weapon=w):
            print(entry.time, v.nick, "down by", a.nick if a else "?", w)
        case tickets.Death(victim=v, disconnected=True):
            print(entry.time, v.nick, "left")
        case tickets.Unexplained(candidates=c):
            print(entry.time, "team", entry.team, entry.delta, [p.nick for p in c])
```

`tickets.ledger(demo)` reads a whole round and returns a frozen `Ledger`: `entries`, the ticket changes and their causes, and `uncharged`, the soldier losses no ticket charged. `demo` is a path to a `.PRdemo` file or a stream of messages. It is eager: one pass over the round, nothing streamed. Game rules behind it: `docs/tickets.md`.

The ledger holds facts only. Summing by team, squad or player, and choosing who gets credit, is up to the caller.

## Entries

An `Entry` is one ticket change: `frame` and `time` of the `Tickets` message (seconds since the first message, staging included), `team` (1 or 2), `delta` (signed, negative for a loss), `remaining` (the team's tickets after it, clamped at 0) and `cause`, what it was charged to. Match on `entry.cause`, or on `Entry(cause=Down(...))` to bind ticket and cause fields at once.

A soldier loss (`Down`, `Death`) has its own `frame` and `time`: when its status change was seen, which can be up to 2 frames before its ticket. Players in causes are `PlayerSnapshot`s as of the event, so team and squad are those at that moment.

| Cause | Fields | Meaning |
| --- | --- | --- |
| `Down` | `victim`, `attacker`, `weapon`, `revivable` | a soldier going down. `attacker` and `weapon` come from the `Kill`, `None` without one. `weapon` is also `None` when the tracker wrote `'?'` (the game gave no weapon). `revivable` is False when killed outright |
| `Death` | `victim`, `downer`, `disconnected` | a soldier gone for good. `downer` is the attacker of their `Down`, if known. A leaver has `disconnected=True` and the victim as of the frame before leaving |
| `Bleed` | - | drift on top of a traced ticket while the team bleeds. None are made yet |
| `Unexplained` | `candidates` | a change no cause was traced to, with the players it may be |

An outright death gives a `Down(revivable=False)` and a `Death` in the same frame. A player who leaves while up gives a `Death` with no `Down` before it.

## How a ticket is traced

- Every `Tickets` message yields entries that add up to its delta. The tracker writes the remaining count only, so bleed since the team's previous message folds into it.
- Each soldier status change that costs a ticket waits for one: up to down, up to dead (two tickets), down to dead, and leaving while up or down. The ticket comes in the change's frame or up to 2 frames later; a loss still uncharged after that goes to `uncharged`.
- A ticket right after a `Kill` is that victim's `Down`.
- The team's other -1 tickets of a frame are charged to its uncharged losses when the counts match one to one; every -1 is interchangeable, so which ticket goes to whom does not matter. When the counts differ, nothing is guessed: each ticket is `Unexplained` with the waiting players as candidates, and those losses are never charged alone afterwards.
- A ticket is final at the end of its frame, so entries come in ticket order (frame, then message) without sorting.
- After a team reaches 0 tickets, the game plays on for about 5 s without taking any. Tickets later in the frame of the zero are still taken. Losses whose ticket could have fallen after that frame are left out of `uncharged`.

## Uncharged losses

`Ledger.uncharged` lists the soldier losses no ticket charged, oldest first, as `Uncharged`. A loss is the same `Down` or `Death` that would be an entry's cause, so one `match` handles both. They are a sign something went off: the game takes no ticket only once the round is ending, and losses from that time are left out. The cut starts at the first `Tickets` at 0 or below; a round that ends by bleed writes no such message, so its last seconds are not cut. They are not entries, because they changed no ticket count.

`Uncharged` has `loss`, the `Down` or `Death`, and `candidate`: True when the loss was offered with others to an `Unexplained` ticket, which may have been its own.

## Not traced yet

- Vehicle losses, flag captures and other mode-specific changes are `Unexplained`.
- Who bleeds is not known yet (it needs the bleed flags), so no team is taken to bleed: drift on top of a traced ticket is `Unexplained`, and a ticket without its `Kill` counts as a soldier's only when it is exactly -1.
- A down written with health 0 reads as dead, so its later death ticket is `Unexplained`.
