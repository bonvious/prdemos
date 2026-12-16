# Ticket ledger design

Builds on the frame-based `GameState` design (`issues/2026-12-09_design_game-state.md`). Game rules, tracker timing and health encoding: `docs/tickets.md`.

## Goal

Explain every ticket change of a round: which event caused it, who gets credit and who bears the cost. Output feeds AARs, notebooks and a Discord bot.

Lossy demos are a given. Whatever can't be attributed is kept as an explicit `Unexplained` entry, never silently dropped or guessed.

## Anchoring

One `Tickets` message is one ticket event. The ledger anchors on these messages instead of reconstructing ticket counts from events. The tracker writes one message per `addTickets` call, with the team's remaining count only: the discrete amount is not written, so bleed folding into a message cannot be split off from a message with no evidence.

## Mechanism

Decided 2026-12-15 in `issues/2026-12-14_grill_ledger-mechanism.md`, with the alternatives considered.

- Per soldier life, not per ticket search. Each costly status change is an item: down (up to down), outright death (up to dead, two tickets), down to dead, leaving up, leaving down. Statuses come from `Player.status`.
- One pass over `GameState.advance()`. Per frame: read the `Kill`, `VehicleDestroyed`, `FlagUpdate` and `Tickets` messages, compare each player's status with the previous frame (a remembered nick no longer in `players` has left), pair, emit. Carried forward: last frame's statuses, changes waiting up to 2 frames, who downed whom, flag owners. Streaming is not a goal; the result is the whole demo.
- Soldiers: a `Kill` finds its change by victim in the same frame and adds attacker and weapon to it. A status change waits up to 2 frames for its ticket; a ticket never comes before its change (measured on 54 demos, `docs/internals/facts.md`). A ticket right after a `Kill` goes to that victim.
- When tickets and candidates do not match one to one, nothing is guessed: if every candidate is the same kind, the entry is that kind with the victim `None` and the candidates attached; if the kind is unknown, it is `Unexplained` with its team and candidates. When counts match, every -1 is interchangeable, so which message goes to whom does not matter.
- Vehicles and flags: a ticket pairs with its evidence in the same frame, `VehicleDestroyed` (written before the ticket) or `FlagUpdate` (after it). The cost is checked against the config table, never used to pair.
- Area attacks are a weapon like any other: the `Kill` names the commander as attacker, as the tracker writes it. The game does not count these as the commander's kills; crediting them is an analysis rule.
- Round end: once a team hits 0 tickets or the clock reaches the round length, the game plays on for 5 s without taking tickets, then the tracker writes `RoundEnd`. Changes in that time are ignored: no ticket can move.
- A ticket is final at the end of its frame, paired or `Unexplained`; no entry is ever revised. Entries carry their ticket's frame, and the ledger is in ticket position order (frame, then message index), which is the order they come out in, so there is no sort. If a rule that needs hindsight ever earns its place, unclear tickets are held aside and placed by ticket position once clear, and the sort comes with it.

## Matching rules

| Evidence in or before the ticket's frame | Entry |
| --- | --- |
| up to down, -1 | `Down` |
| up to dead, -1 and -1 | `Down(revivable=False)` and `Death` |
| down to dead, -1, ticket in the change's frame or up to 2 frames later | `Death`, with who downed them |
| up or down to disconnected, -1 | `Death(disconnected=True)`, with who downed them if down |
| `VehicleDestroyed` of that team's costed vehicle, ticket right after it | `VehicleLoss`, charged the table cost; the rest of the delta is drift |
| capture `FlagUpdate` right after the ticket, of a flag the team held before it went neutral | `FlagLoss`, charged the mode's cost; the rest of the delta is drift |
| residual on top of an explained message while the team bleeds | `Bleed` |
| nothing | `Unexplained`, with team and candidates |

## Bleed

- Bleed is applied by the engine and writes no message. It folds into the next `Tickets` delta of the team (`docs/tickets.md`, Ticket bleed).
- A residual on top of an explained message becomes a `Bleed` entry only while the team bleeds, otherwise `Unexplained`. A message with no evidence stays whole as `Unexplained`, drift included: it has a cause of its own, and its size is not in the demo.
- Who bleeds is judged at each `Tickets` message of the team, from 10 minutes into the round (`briefing_time` + 600 s into the demo). Layers on the game's old bleed system bleed from round start; the demo does not show it, so they are a list in the code.
- On a known layer the game's own area rule decides, from `GameState.bleeding_team` and the flag table shipped with the library (decided 2026-12-16, `issues/2026-12-16_plan_flag-table.md`). It needs no mains: they are worth 0.
- On an unknown layer (custom maps, older layouts) the fallback is the last-flag rule: a team bleeds when every flag but its mains is the enemy's. AAS flags fall in route order, so the enemy then holds the team's last flag. A neutral flag the enemy held before counts as the enemy's. Mains are taken as each team's flags at round start with the smallest radius, ties included (several on Beirut, Adak, Vadso City, Belyaevo Alternative).
- Misses show as `Unexplained`, never as a false `Bleed` (`docs/api/tickets.md`, Bleed).

## Entries

An `Entry` holds the ticket change and its `cause`; one class per cause. All `@dataclass(frozen=True, slots=True, kw_only=True)`, matched with `case` like protocol messages. Composition, not inheritance (decided 2026-12-15): an entry has a cause rather than being one, a loss no ticket charged is the bare cause in `Ledger.uncharged`, and a soldier loss keeps its own frame, which can be up to 2 frames before its ticket's.

```python
class Entry:            frame, time, team, delta, remaining, cause
class Down:             frame, time, victim, attacker, weapon, revivable
class Death:            frame, time, victim, downer, disconnected
class VehicleLoss:      frame, time, vehicle, attacker
class FlagLoss:         frame, time, flag, capturing_team, cappers
class Bleed:            -
class Unexplained:      candidates
class Uncharged:        loss, candidate
```

- `frame` is the number of `Ticks` messages seen; `time` is seconds since round start. The word "tick" is avoided because prdemos uses it for both the 0.04 s unit and the snapshot.
- Players in entries (`victim`, `attacker`, `downer`, `vehicle.occupants`, `vehicle.last_driver`, `candidates`) are `PlayerSnapshot`s taken at capture with `player.snapshot()`, so the type says it is a moment and nothing can change it later. The live `Player` would change under the entry and, once players link to live vehicles, drag in the vehicle and the other occupants. States are with team and squad as of the event, so analyses can sum by squad and tell own goals from enemy action.
- The casualties are `vehicle.occupants`: every player inside at the moment of loss as `PlayerSnapshot`s taken at capture, seat included (slim `VehicleLoss`, decided 2026-12-15: the snapshot already holds them, so the loss does not copy them). Everyone inside dies outright, so each has a `Down(revivable=False)` and a `Death` in the loss frame. The demo has no crew or passenger flag, and which seats count as crew is a reading (door gunners), so the ledger records seats only.
- `Down` is the first ticket of a soldier going down, named after the event rather than the tracker's `Kill` message: an outright death also produces a `Down`, and "Kill then Death" would read as two deaths. `revivable` is False on an up to dead change, so no revive was possible. It says nothing about whether a revive happened.
- Own goals (teamkills, suicides, friendly vehicle kills) are not stored. An analysis derives them from the players' teams.
- `vehicle` is the `VehicleSnapshot` taken at the `VehicleDestroyed` message (id, name, type, team, health, occupants, last driver). The id is the vehicle's identity for the round: the tracker's counter is unique and never reused, and raw messages refer to it, so analyses can join on it.
- `vehicle.last_driver` is the last player in seat 0, so an empty vehicle's loss still links to whoever had it. When the driver is inside, it is the seat 0 casualty. Which squad a loss is charged to is a reading.
- A vehicle ticket is charged the game's table cost, clamped to the tickets the team had, and the rest of the delta is an `Unexplained` drift entry before it (decided 2026-12-15, replacing the observed amount): bleed folds into the same message, and putting it on the vehicle would inflate vehicle sums. Once bleed is traced the drift becomes `Bleed`. A delta smaller than the cost goes to the vehicle whole.
- A vehicle's ticket is the team's `Tickets` message right after its `VehicleDestroyed`: the game's event handler writes both back to back. A costed loss without one is uncharged. A `VehicleDestroyed` written after the frame's `PlayerUpdate` is the tracker removing a vehicle gone from the engine, not a destruction, and makes no loss.
- A leaver's `Death` has `disconnected=True` and the victim as of the frame before leaving, since leaving clears the squad.
- `victim` is `None` when several candidates of one kind share the tickets; the candidates are attached (where they live is an implementation choice).

## API

```python
ledger = prd.tickets.ledger(demo)
ledger.entries
```

- `ledger()` is eager: one pass over `GameState.advance()`, as in Mechanism. No lookahead buffer, no seeking.
- `GameState` stays a forward-only generator of frames (001). It tracks only what the ledger needs for now: players (team, squad, status, health, seat), vehicles (team, type, occupants) and flags (owner, and `last_owner`, the team that held it before it last went neutral: the game charges that team when the other one captures). Work stays in the `tickets` module until it is a fact of the game, means the same to every consumer and is easy to get wrong when redone; a count of consumers alone is not the test.
- No views. Summing by team, player or squad and choosing who gets credit are analysis, so they live with each consumer (notebook, bot). Shared analysis code comes only once two consumers want the same reading.
- No pandas; formatting for print or Discord lives outside the module.

## GameState objects

- `GameState` holds live `Player` and `Vehicle` objects and updates them each frame. Two classes: a live `Player` with every field, updated in place, and a frozen `PlayerSnapshot` with the same fields, taken with `player.snapshot()`. A test checks that the fields match. The snapshot is cached until a field changes, so taking one each frame costs a new object only on change. Decided 2026-12-15, reversing the 2026-12-14 pick of one entity holding a frozen state: the live vehicle link belongs on the live object and the vehicle id on the snapshot, which one class holding a state can't do without storing the vehicle twice. Comparison in slice 2c.
- `Player.status` (`Status`: up, down, dead, disconnected) is worked out from the tracker's alive flag and health, since neither says it alone. Decided 2026-12-14 in `issues/2026-12-14_grill_ledger-mechanism.md`.
- Objects reference each other directly: `player.vehicle` is the `Vehicle` (with `seat_number` and `seat_name` on the player), `vehicle.occupants` its `Player`s. Getting out updates both sides. `vehicle.last_driver` keeps the last player in seat 0 after they leave. `vehicle.destroyed` is the vehicle's snapshot taken at its `VehicleDestroyed`, with who was inside: the frame's `PlayerUpdate` comes after the message and already has them out (measured, `docs/internals/facts.md`). A `PlayerSnapshot` holds the vehicle as a `VehicleSeat` (id and seat), never the live object.
- Player ids stay internal: they are reused slots, so they only route incoming messages to objects. A player's identity is the nick, the name without the clan prefix (decided 2026-12-14, `issues/2026-12-14_decision_player-tag.md`). A vehicle's identity is its id: `Vehicle.id` is public, unique within the round and never reused.
- No `Frame` type. A frame, as in film, is the state at a moment: `state.frame` (number of `Ticks` seen) and `state.time`. `for messages in state.advance():` yields each step's messages as a tuple (everything between two `Ticks`), with the state already updated by them, so one loop gives events and state. The tuple is immutable, so capture keeps `(state.frame, state.time, messages)`. No `state.messages` attribute: it would read as all messages so far. Messages refer to players by slot id, so `state.player(id)` resolves a slot to whoever holds it now: the one public use of player ids, valid only for the current frame's messages. State is applied per frame, so a slot changing hands within one frame resolves to the new holder (the same one-frame limit as matching).
- `player.id` is the current slot, or the last one after leaving. In a snapshot kept by an entry it is the slot at capture, for joining an entry with that frame's raw messages, never an identity.
- `Player` mirrors the game's own counters (`score`, `teamwork_score`, `kills`, `deaths`) from `PlayerUpdate`. The game restores them on reconnect, and the tracker writes the restored numbers. `deaths` skips teamkill victims; true deaths come from the ledger, not from a counter of ours.
- `PlayerAdd` creates a `Player` with the tracker's defaults and points the slot at it; `PlayerRemove` unlinks it and clears soldier, vehicle and squad, as the game does. `GameState.everyone` keeps every player by name, so a reconnect brings back the same `Player` with a fresh state: the tracker's first update after a reconnect is a diff against its defaults. A held reference keeps the right person and `is` compares people.
- Slot evidence (three Alliance AAS demos, 32/64/128 players): 54-64 ids passed between different players per round (one id held by four), 14-22 players reconnected under a new id (one had three), and the hash was present for every player in two demos and for none in the third. The tracker itself keys players by name (`realitytracker.py:618`). So the name is the per-round identity and the hash is optional.
- Vehicle ids are the tracker's per-round counter (`realitytracker.py:717-725`), never reused within a round.
- Consumers that keep state past the current frame keep the `PlayerSnapshot`s they need. `tickets` does this at capture: each entry stores the involved players' snapshots, because entries are read after the whole round.

## Attribution readings

Attribution is not a fact of the demo. The game credits the last hitter for the kill; that is one choice among several. The library makes no choice: the ledger stores evidence only, and each analysis picks a reading. The table lists the readings considered, for analyses to choose from.

| Choice | Suggested reading | Alternatives | Evidence |
| --- | --- | --- | --- |
| Kill credit | shooter (`Kill.attacker`) | shared with vehicle crew | game gives crew a 50% assist bonus (`SCORE_ASSIST_VEHICLE`, `realityscoring.py:20`) |
| Vehicle loss cost | seat 0 (driver or pilot) | whole crew split; nobody | game deducts vehicle worth from each player who dies in it (`realityscoring.py:818-822`). Crew vs passenger is ambiguous (door gunners, humvee gunners), seat 0 is not |
| Final death credit | player who downed them | nobody; split with finisher | game credits the last hitter |
| Flag loss | team total | players in the cap zone | the tracker does not record cappers; they would be inferred from positions |
| Area attack | team, never credited to a player | commander | one shared asset per team; whoever triggers it first gets it |

## Scope

- v1: AAS (the game's "cq").
- Later: insurgency, skirmish if needed.
- Other modes must not crash; their unknown changes land in `Unexplained`.

## Testing

- Unit tests on synthetic frame streams, one per matching rule, plus `GameState` commander detection and squad snapshots.
- Committing a real demo as a golden test: decide later.
- Idea: a `ticket-audit` command reporting the `Unexplained` share per demo across a demo collection.

## Known gaps

- Leaving costs one ticket, up or down (418 up-then-leave changes paired one to one in normal games). That fits the engine firing `PlayerDeath` without `PlayerKilled`, inferred from counts without engine source. Up then leave is the only `Death` with no `Down` before it.
- A down written with health 0 reads as dead (`docs/internals/facts.md`), so its later death ticket stays `Unexplained`. Rare; the ticket count in its frame (one for a down, two for an outright death) could tell them apart if it ever matters.
- Commander detection (squad 0 plus the leader flag) should be confirmed on more demos.
- The entries made from one `Tickets` message add up to its delta.
- A cost is capped by the tickets the team had left: a team on 2 tickets losing a 10-ticket tank loses 2. The matcher expects `max(cost, -remaining_before)`. Demos may let tickets go below 0; the ledger clamps at 0, as the game shows.
- A down's `Tickets` follows its `Kill` directly: both are written by `PlayerKilled` listeners, run one after another in a fixed order, tracker first. Pairing uses this only to give a ticket right after a `Kill` to its victim.
- A `Kill` without a ticket yields nothing. Seen on a bugged map where one team started at 4 tickets and later downs charged nothing.
- Not supported: one-life events (a death and a ban in one frame show as one change for two tickets), tickets overridden on the server, custom ticket costs.
