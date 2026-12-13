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
class Down:             victim, attacker, revivable, squads
class Death:            victim, downer, squads
class VehicleLoss:      vehicle, attacker, crew, squads
class FlagLoss:         flag, capturing_team
class AreaAttack:       victim, commander
class Bleed:            -
class Unexplained:      candidates
```

- `frame` is the number of `Ticks` messages seen; `time` is seconds since round start. The word "tick" is avoided because prdemos uses it for both the 0.04 s unit and the snapshot.
- `squads` holds the squad of each involved player at the moment of the event, so squad views can use either event-time or end-of-round squads.
- `crew` holds every seated player, so crew-based policies need no schema change.
- `Down` is the first ticket of a soldier going down, named after the event rather than the tracker's `Kill` message: an outright death also produces a `Down`, and "Kill then Death" would read as two deaths. `revivable` is False when health went straight to 0 without the wounded state (-2), so no revive was possible. It says nothing about whether a revive happened.
- Own goals (teamkills, suicides, friendly vehicle kills) are not stored. They are derived from the teams of attacker and victim.

## API

```python
ledger = prd.tickets.ledger(demo)
ledger.entries
ledger.by_team()
ledger.by_player(attribution=prd.tickets.Attribution())
ledger.by_squad(at="event")  # or "end"
```

- `ledger()` is eager. It walks `GameState.frames()` once, capturing the facts the matcher needs per frame (messages, health transitions, crews, squads, flag owners), then matches over that list in as many passes as needed. No lookahead buffer, no seeking.
- `GameState` stays a forward-only generator of frames (001). It tracks only what the ledger needs for now: players (team, squad, health, seat), vehicles (team, type, crew) and flags (owner, neutralize history). Feature toggles come with a second consumer.
- Views return lists of frozen rows. No pandas; formatting for print or Discord lives outside the module.
- `by_team()` covers every change to a team's tickets: enemy action, own goals, vehicle losses, flags, bleed, area attacks, unexplained. Signed.
- `by_player()` gives credit (enemy tickets caused), cost (own tickets lost), own goals and net.

## Policy choices

Attribution is not a fact of the demo. The game credits the last hitter for the kill; that is one choice among several. Policies live in a frozen `Attribution` object passed to the views. The ledger stores evidence only, so changing a policy never re-reads the demo.

| Choice | v1 default | Alternatives | Evidence |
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

- Unit tests on synthetic frame streams, one per matching rule and per policy option, plus `GameState` commander detection and squad snapshots.
- Committing a real demo as a golden test: decide later.
- Idea: a `ticket-audit` command reporting the `Unexplained` share per demo across a demo collection.

## Known gaps

- Two players reaching health 0 in the same frame with one ticket: ambiguous.
- The one-frame lag on some final deaths is observed in one demo. It should be confirmed on more demos and servers.
- Commander detection (squad 0 plus the leader flag) should be confirmed on more demos.
- An `Unexplained` entry's delta includes any bleed since the previous `Tickets` message, because its discrete amount is unknown.
- Bleed is a residual. Its plausibility should be checked against the flag state, since a misclassified event would hide in it.
- Bleed window: a residual becomes `Bleed` only while the team may be bleeding (rules in `docs/tickets.md`, Area bleed), otherwise `Unexplained`. Certain no-bleed: the first 10 minutes. Later only when no enemy is inside the radius of the team's flags, since cap progress has no message and starts the bleed on a last flag. Needs flag state (slice 5) and player positions. An `areaValue` table per map would make it exact.
