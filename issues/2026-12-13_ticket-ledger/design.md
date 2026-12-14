# Ticket ledger design

Builds on the frame-based `GameState` design (`issues/2026-12-09_design_game-state.md`). Game rules, tracker timing and health encoding: `docs/tickets.md`.

## Goal

Explain every ticket change of a round: which event caused it, who gets credit and who bears the cost. Output feeds AARs, notebooks and a Discord bot.

Lossy demos are a given. Whatever can't be attributed is kept as an explicit `Unexplained` entry, never silently dropped or guessed.

## Anchoring

One `Tickets` message is one ticket event. The ledger anchors on these messages instead of reconstructing ticket counts from events.

## Timing in matching

The matcher pairs events with events exactly, and events with state within ±1 frame.

## Spike: one 64-player AAS demo

Observed in one 64-player AAS demo (558 kills):

| Count | Sequence |
| --- | --- |
| 338 | `Kill`, hp -2, hp 0, respawn |
| 129 | `Kill`, hp -2, `Revive` |
| 89 | `Kill`, hp 0 directly (killed outright, mostly inside vehicles) |

Of the hp -2 to 0 transitions, 320 have their -1 ticket in the same frame and 25 one frame later. About 13 hp drops from healthy to 0 have no ticket at all (likely kit swaps, team changes, round end) and must not be read as deaths.

## Matching rules

For each `Tickets` message, the cause is found from its frame:

| Evidence | Entry |
| --- | --- |
| `Kill` of a player of that team, -1 | `Down` |
| health -2 to 0 of a player of that team within ±1 frame, -1 | `Death`, credited to the player who downed them |
| `Kill` straight to health 0, second -1 in the same frame | `Death` (with a `Down(revivable=False)` from the same `Kill`) |
| `VehicleDestroyed` of that team's vehicle | `VehicleLoss` |
| flag neutralized then captured by the other team | `FlagLoss` |
| `Kill` with an `artillery_*` weapon | `AreaAttack` (and its `Death`) |
| drift between consecutive messages | `Bleed` |
| nothing matches | `Unexplained`, with candidate players if any |

Two players reaching health 0 in the same frame with one unmatched ticket produce `Unexplained` with both as candidates.

Deployable mortars (`deployable_mortar_*`) are not area attacks. They are a player-operated asset and are credited to the gunner like any other weapon.

Artillery kills name the commander as attacker (squad 0 with the leader flag). The requesting squad leader is not recorded and is not inferred.

## Entries

One base class plus one class per cause, all `@dataclass(frozen=True, slots=True, kw_only=True)`, matched with `case` like protocol messages.

```python
class TicketEvent:      frame, time, team, delta, remaining
class Down:             victim, attacker, revivable
class Death:            victim, downer
class VehicleLoss:      vehicle, attacker, casualties, last_driver
class FlagLoss:         flag, capturing_team
class AreaAttack:       victim, commander
class Bleed:            -
class Unexplained:      candidates
```

- `frame` is the number of `Ticks` messages seen; `time` is seconds since round start. The word "tick" is avoided because prdemos uses it for both the 0.04 s unit and the snapshot.
- Players in entries (`victim`, `attacker`, `downer`, `casualties`, `last_driver`, `candidates`) are `PlayerSnapshot`s taken at capture: a frozen type, separate from the live `Player`, so the type says it is the past and nothing can change it later. A deep copy of `Player` would drag in its vehicle and the other occupants and stay mutable, with team and squad as of the event, so analyses can sum by squad and tell own goals from enemy action.
- `casualties` holds every player inside at the moment of loss as `PlayerSnapshot`s taken at capture, seat included. Everyone inside dies outright, so each has a `Down(revivable=False)` and a `Death` in the loss frame. The demo has no crew or passenger flag, and which seats count as crew is a reading (door gunners), so the ledger records seats only.
- `Down` is the first ticket of a soldier going down, named after the event rather than the tracker's `Kill` message: an outright death also produces a `Down`, and "Kill then Death" would read as two deaths. `revivable` is False when health went straight to 0 without the wounded state (-2), so no revive was possible. It says nothing about whether a revive happened.
- Own goals (teamkills, suicides, friendly vehicle kills) are not stored. An analysis derives them from the players' teams.
- `vehicle` is a frozen copy of the `Vehicle` at the loss (id, team, type). The id is the vehicle's identity for the round: the tracker's counter is unique and never reused, and raw messages refer to it, so analyses can join on it.
- `last_driver` is the last player in seat 0, so an empty vehicle's loss still links to whoever had it. When the driver is inside, it is the seat 0 casualty. Which squad a loss is charged to is a reading.

## API

```python
ledger = prd.tickets.ledger(demo)
ledger.entries
```

- `ledger()` is eager. It walks `GameState.advance()` once, capturing the facts the matcher needs per frame (messages, health transitions, player copies, flag owners), then matches over that list in as many passes as needed. No lookahead buffer, no seeking.
- `GameState` stays a forward-only generator of frames (001). It tracks only what the ledger needs for now: players (team, squad, health, seat), vehicles (team, type, occupants) and flags (owner, neutralize history). Feature toggles come with a second consumer.
- No views. Summing by team, player or squad and choosing who gets credit are analysis, so they live with each consumer (notebook, bot). Shared analysis code comes only once two consumers want the same reading.
- No pandas; formatting for print or Discord lives outside the module.

## GameState objects

- `GameState` holds live mutable `Player` and `Vehicle` objects and updates them in place each frame. No snapshots, no copies.
- Objects reference each other directly: `player.vehicle` is the `Vehicle` (with `seat_number` and `seat_name` on the player), `vehicle.occupants` its `Player`s. Getting out updates both sides. `vehicle.last_driver` keeps the last player in seat 0 after they leave.
- Player ids stay internal: they are reused slots, so they only route incoming messages to objects. A player's identity is the name (hash when present). A vehicle's identity is its id: `Vehicle.id` is public, unique within the round and never reused.
- No `Frame` type. A frame, as in film, is the state at a moment: `state.frame` (number of `Ticks` seen) and `state.time`. `for messages in state.advance():` yields each step's messages as a tuple (everything between two `Ticks`), with the state already updated by them, so one loop gives events and state. The tuple is immutable, so capture keeps `(state.frame, state.time, messages)`. No `state.messages` attribute: it would read as all messages so far. Messages refer to players by slot id, so `state.player(id)` resolves a slot to whoever holds it now: the one public use of player ids, valid only for the current frame's messages. State is applied per frame, so a slot changing hands within one frame resolves to the new holder (the same one-frame limit as matching).
- `Player.id` is the current slot: current state, unlinked on remove. `PlayerSnapshot.id` is the slot at capture, for joining an entry with that frame's raw messages, never an identity.
- `Player` mirrors the game's own counters (`score`, `teamwork_score`, `kills`, `deaths`) from `PlayerUpdate`. The game restores them on reconnect, so a new object for a returning player gets the carried-over numbers. `deaths` skips teamkill victims; true deaths come from the ledger, not from a counter of ours.
- `PlayerAdd` creates a new `Player` (name, hash, team, squad, health, vehicle) and points the slot at it; `PlayerRemove` unlinks it. A reused slot gets a fresh object, so a held reference keeps the right person. A reconnect is a new object with the same name.
- Slot evidence (three Alliance AAS demos, 32/64/128 players): 54-64 ids passed between different players per round (one id held by four), 14-22 players reconnected under a new id (one had three), and the hash was present for every player in two demos and for none in the third. The tracker itself keys players by name (`realitytracker.py:618`). So the name is the per-round identity and the hash is optional.
- Vehicle ids are the tracker's per-round counter (`realitytracker.py:717-725`), never reused within a round.
- Consumers that keep state past the current frame copy what they need. `tickets` does this at capture: each entry stores frozen copies of the involved players, because entries are read after the whole round.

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

- Two players reaching health 0 in the same frame with one ticket: ambiguous.
- The one-frame lag on some final deaths is observed in one demo. It should be confirmed on more demos and servers.
- Commander detection (squad 0 plus the leader flag) should be confirmed on more demos.
- An `Unexplained` entry's delta includes any bleed since the previous `Tickets` message, because its discrete amount is unknown.
- The entries made from one `Tickets` message add up to its delta. Bleed has no message of its own, so a message carrying a known cost plus drift yields the cause entry and a `Bleed` entry.
- A cost is capped by the tickets the team had left: a team on 2 tickets losing a 10-ticket tank loses 2. The matcher expects `max(cost, -remaining_before)`. Demos may let tickets go below 0; the ledger clamps at 0, as the game shows.
- A down's `Tickets` follows its `Kill` directly: both are written by `PlayerKilled` listeners, run one after another in a fixed order, tracker first. The matcher relies on that order.
- Two final deaths in one state update with two tickets become two `Death`s. The ticket times are exact; only which ticket belongs to which player is arbitrary. Decided (2026-12-14): kept as is, not modelled as uncertainty. Health gives each player's death frame exactly, so every candidate certainly died and per-player counts are exact. A frame is the tracker's time unit, and the swap is limited to deaths at most two frames apart on the same team.
- A `Kill` without a ticket yields nothing. Seen on a bugged map where one team started at 4 tickets and later downs charged nothing.
- Bleed is a residual. Its plausibility should be checked against the flag state, since a misclassified event would hide in it.
- Bleed window: a residual becomes `Bleed` only while the team may be bleeding (rules in `docs/tickets.md`, Area bleed), otherwise `Unexplained`. Certain no-bleed: the first 10 minutes. Later only when no enemy is inside the radius of the team's flags, since cap progress has no message and starts the bleed on a last flag. Needs flag state (slice 5) and player positions. An `areaValue` table per map would make it exact.
