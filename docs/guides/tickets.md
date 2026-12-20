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
        case tickets.VehicleLoss(vehicle=v, attacker=a):
            print(
                entry.time,
                v.name,
                "by",
                a.nick if a else "?",
                len(v.occupants),
                "inside",
            )
        case tickets.FlagLoss(flag=f, capturing_team=t, cappers=c):
            print(entry.time, "flag", f, "taken by team", t, [p.nick for p in c])
        case tickets.Unexplained(candidates=c):
            print(entry.time, "team", entry.team, entry.delta, [p.nick for p in c])
```

`tickets.ledger(demo)` reads a whole round and returns a frozen `Ledger`: `entries`, the ticket changes and their causes, and `uncharged`, the losses no ticket charged. `demo` is a path to a `.PRdemo` file or a stream of messages. It is eager: one pass over the round, nothing streamed. Game rules behind it: `docs/tickets.md`.

The ledger holds facts only. Summing by team, squad or player, and choosing who gets credit, is up to the caller.

## Entries

An `Entry` is one ticket change: `frame` and `time` of the `Tickets` message (seconds since the first message, staging included), `team` (1 or 2), `delta` (signed, negative for a loss), `remaining` (the team's tickets after it, clamped at 0) and `cause`, what it was charged to. Match on `entry.cause`, or on `Entry(cause=Down(...))` to bind ticket and cause fields at once.

A loss (`Down`, `Death`, `VehicleLoss`, `FlagLoss`) has its own `frame` and `time`: for a soldier, when the status change was seen, which can be up to 2 frames before its ticket; for a vehicle, its `VehicleDestroyed`; for a flag, its capture's `FlagUpdate`; both in the ticket's frame. Players in causes are `PlayerSnapshot`s as of the event, so team, squad and seat are those at that moment.

| Cause | Fields | Meaning |
| --- | --- | --- |
| `Down` | `victim`, `attacker`, `weapon`, `revivable`, `seat` | a soldier going down. `attacker` and `weapon` come from the `Kill`, `None` without one. `weapon` is also `None` when the tracker wrote `'?'` (the game gave no weapon). `revivable` is False when killed outright. `seat` is the `VehicleSeat` the victim was in the frame before, `None` on foot: the game takes a dead soldier out of their vehicle in the frame of the drop, so `victim` is never in one |
| `Death` | `victim`, `down`, `disconnected` | a soldier gone for good. `down` is the `Down` that began this life's end, so its `attacker` is who downed them and its `weapon` what with; `None` when up then leave or already down when first seen. A revive ends a `Down`, so it never carries over to a later death. A leaver has `disconnected=True` and the victim as of the frame before leaving |
| `VehicleLoss` | `vehicle`, `attacker` | a vehicle of the team destroyed. `vehicle` is a `VehicleSnapshot` as of the loss: `name`, `type`, `team`, `occupants` (who was inside, each with their seat) and `last_driver` (the last player in seat 0, inside or not). `attacker` is who the game credits, `None` when it gave no one |
| `FlagLoss` | `flag`, `capturing_team`, `cappers` | a flag the team held, captured by the enemy after neutralizing it. `flag` is the map's `ControlPointID` (`GameState.flag(id)` has its position). Charged the game mode's cost, 30 on AAS and 10 on skirmish; bleed folded into the message is split off as drift. A map can override a flag's cost, which the demo does not carry. `cappers` are the capturing team's players the game paid capture score in that frame, those in the flag's trigger; see Cappers |
| `Bleed` | - | drift on top of a traced ticket of a team that bleeds, see Bleed below |
| `Unexplained` | `candidates` | a change no cause was traced to, with the players it may be |

An outright death gives a `Down(revivable=False)` and a `Death` in the same frame. Everyone inside a destroyed vehicle dies outright, so each occupant has their own `Down` and `Death` next to the `VehicleLoss`. A player who leaves while up gives a `Death` with no `Down` before it.

## How a ticket is traced

- Every `Tickets` message yields entries that add up to its delta. The tracker writes the remaining count only, so bleed since the team's previous message folds into it.
- Each soldier status change that costs a ticket waits for one: up to down, up to dead (two tickets), down to dead, and leaving while up or down. The ticket comes in the change's frame or up to 2 frames later; a loss still uncharged after that goes to `uncharged`.
- A ticket right after a `Kill` is that victim's `Down`.
- A ticket right after a `VehicleDestroyed` of its team's vehicle is that `VehicleLoss`. The entry gets the game's cost for the vehicle (`prd.ticket_cost`); bleed folded into the message is split off as drift. Wrecks and free vehicles (deployables, boats, parachutes) cost nothing and make no loss, nor does a vehicle that vanished from the engine without being destroyed (`Vehicle.vanished`).
- A ticket right before the `FlagUpdate` of a capture is that `FlagLoss`, when the flag's `last_owner` (the team that held it before it went neutral) pays. A flag neutral at the start costs nothing on its first capture, and a flag won back costs nothing.
- The team's other -1 tickets of a frame are charged to its uncharged losses when the counts match one to one; every -1 is interchangeable, so which ticket goes to whom does not matter. When the counts differ, nothing is guessed: each ticket is `Unexplained` with the waiting players as candidates, and those losses are never charged alone afterwards.
- A ticket is final at the end of its frame, so entries come in ticket order (frame, then message) without sorting.
- After a team reaches 0 tickets, the game plays on for about 5 s without taking any. Tickets later in the frame of the zero are still taken. Losses whose ticket could have fallen after that frame are left out of `uncharged`.

## Bleed

The ledger judges whether a team bleeds at each of its `Tickets` messages, from 10 minutes after briefing, or from briefing on the 13 AAS layers of the game's old bleed system:

- On a known layer (`docs/guides/game-state.md`, Known layers), by the game's own rule: `GameState.bleeding_team`, the area values the layer's config gives each team over the flags it holds.
- On an unknown layer (custom maps, older layouts), by the last-flag rule: a team bleeds when every flag but its mains is the enemy's. A team's mains are its flags at round start with the smallest radius, ties included. On AAS flags fall in route order, so the enemy then holds the team's last flag. A neutral flag the enemy held before counts as the enemy's.
- Drift on top of a traced ticket of a bleeding team is `Bleed`, otherwise `Unexplained`. A ticket without its `Kill` counts as a soldier's when it is -1, or more while the team bleeds.

Missed bleed shows as `Unexplained`, on any layer:

- Bleed that stops before the team's next ticket, as when the team starts draining its bleed flag back: the game leaves a flag being drained out of the sums, and the demo does not show the drain.

On unknown layers the last-flag rule also misses:

- An uncapturable flag bigger than the mains, as on the Falklands, is taken for a flag the team holds, so that team's bleed is never seen.
- Layers whose area values do not follow the last flag, such as those where every flag is worth the same and any few make the enemy bleed.
- Bleed while a flag the enemy never held is neutral.

## Cappers

The game pays 50 teamwork score to each of the capturing team's players in the flag's trigger, at the capture and at the neutralize before it. The tracker writes no list of them, but it writes teamwork score in the capture's frame, so `FlagLoss.cappers` are the capturing team's players whose teamwork score rose by 50 or more in that frame. Squad leader and commander bonuses only add to a capper's 50. When the team captures or neutralizes several flags in one frame, each capper goes to the nearest of them; that came up once in 8 pub rounds. Rare misses: a squad leader just outside the trigger with 5 or more of their squad capping earns 60 or more in bonuses and reads as a capper, as does a player paid 50 for something else in that frame; a server that scores no teamwork gives no cappers. A player who joined in the capture's frame is left out.

## Uncharged losses

`Ledger.uncharged` lists the losses no ticket charged, oldest first, as `Uncharged`: soldiers whose wait ran out, costed vehicles with no ticket right after their `VehicleDestroyed`, and charged captures with no ticket right before their `FlagUpdate`. A loss is the same `Down`, `Death`, `VehicleLoss` or `FlagLoss` that would be an entry's cause, so one `match` handles both. They are a sign something went off: the game takes no ticket only once the round is ending, and losses from that time are left out. The cut starts at the first `Tickets` at 0 or below; a round that ends by bleed writes no such message, so its last seconds are not cut. They are not entries, because they changed no ticket count.

`Uncharged` has `loss`, the `Down`, `Death`, `VehicleLoss` or `FlagLoss`, and `candidate`: True when the loss was offered with others to an `Unexplained` ticket, which may have been its own.

## Not traced yet

- Mode-specific changes (area attacks, insurgency caches, outposts) are `Unexplained`.
- The loss of a vehicle nobody ever entered: the tracker never knew it and writes no message, so its ticket is `Unexplained`.
- Coop and vehicle warfare are not supported.
- A down written with health 0 reads as dead, so its later death ticket is `Unexplained`.
