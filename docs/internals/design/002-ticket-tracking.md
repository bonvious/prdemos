# Ticket Tracking

Status: accepted, not implemented. Builds on 001 (frame-based `GameState`).

## Goal

Explain every ticket change of a round: which event caused it, who gets credit and who bears the cost. Output feeds AARs, notebooks and a Discord bot.

Lossy demos are a given. Whatever can't be attributed is kept as an explicit `Unexplained` entry, never silently dropped or guessed.

## How PR changes tickets

From the PR server python (`mods/pr/python/game/`). Values are from `realityconfig_public.py`; other server configs can override them.

### One message per discrete change

Every discrete ticket change goes through `PRGameMode.addTickets(team, delta)` (`realitygamemode.py:230`). It fires `TicketsChanged`, and the tracker writes `TicketsTeam1` / `TicketsTeam2` with the new remaining count (`realitytracker.py:242, 289`). The delta is not written; it is the difference from the previous message for that team.

`addTickets` ignores a zero delta, a team other than 1 or 2, and any change during the 5 s round-ending window (`g_end`).

So one `Tickets` message is one ticket event. The ledger anchors on these messages instead of reconstructing ticket counts from events.

### Sources

| Source | Code | Amount | Team charged |
| --- | --- | --- | --- |
| Soldier wounded (`PlayerKilled`) | `realitygamemode.py:204` | -1 | victim's |
| Soldier gone for good (`PlayerDeath`) | `realitygamemode.py:195` | -1 | victim's |
| Vehicle destroyed | `realitygamemode.py:212` | by vehicle type, below | vehicle's |
| Flag captured | `realityflags.py:388` | `TICKETS_CP` = 30, or the flag's `enemyTicketLossWhenCaptured` | flag's previous owner |
| Area bleed | `realityflags.py:132-201` | continuous rate | team with weaker area value |
| Insurgency caches, CNC outposts, objective mode | `gamemodes/*.py` | config values, some positive | per mode |

Consequences:

- A soldier who dies for good costs 2 tickets: down and final death. A revived soldier costs 1. A soldier killed without a wounded state (typically inside an exploding vehicle) costs both in the same moment.
- The attacker never affects tickets. Enemy kills, teamkills and suicides charge the victim's team the same.
- A vehicle loss charges the vehicle's team regardless of the attacker. Wrecks and soldiers are skipped. The type comes from the root vehicle template via `CONSTANTS.getVehicleType` (substring match on `vehicleTypeMap`).
- A flag costs tickets only on neutralize followed by capture by the same team. Per-flag overrides exist, so the ledger takes the amount from the observed delta, not from a constant.
- Area bleed is applied by the engine through `setTicketChangePerSecond`, not `addTickets`. It produces no message and shows up only as drift between consecutive `Tickets` messages.
- Tickets can rise in some modes (insurgency cache destroyed, `insurgency.py:403`). Ledger deltas are signed.

### Vehicle ticket costs (`C['TICKETS']`)

| Type | Tickets |
| --- | --- |
| Ship | -50 |
| Armor, IFV, Jet, Attack heli | -10 |
| Turboprop | -7 |
| Heli, Recon, AAV, APC | -5 |
| AFV, ALC, Transport | -2 |
| Soldier | -1 |
| Free | 0 |

`get_ticket_cost` in `_vehicles.py` uses its own pattern list. It should be checked against `vehicleTypeMap` in `realityconstants.py`. The ledger itself does not depend on it.

## Tracker timing

The tracker writes on two channels (`realitytracker.py:10, 84, 121-132`):

- **Events** (`Kill`, `Revive`, `Tickets`, `VehicleDestroyed`, flag changes) are written the moment the game fires them.
- **State** (`PlayerUpdate`, `VehicleUpdate`: health, alive, seat, squad, position, score) is written as diffs once per update interval (`g_update_interval`, default 0.3 s), followed by a `Ticks` message.

A frame is everything between two `Ticks` messages (001's "tick"; see the tick-naming issue). Rules that follow:

- Events relative to events: exact order.
- Events relative to state: up to one frame apart, in either direction.
- State relative to state: same snapshot.

The matcher pairs events with events exactly, and events with state within ±1 frame.

## Health encoding

`PlayerUpdateRecord.health` (`realitytracker.py:473-486`):

- 0-100: soldier alive, damage value.
- -2: soldier exists but damage is out of range. This is the wounded state.
- 0 is also written when the player has no soldier object. After a down this means the final death.
- -128: error reading damage.

`is_alive` is `isAlive() and not isManDown()` (`:511`), so it turns false on the down and does not change on the final death. It cannot detect a give-up or bleed-out.

The `deaths` counter skips teamkill victims (`realityscoring.py:511`) while tickets don't, so it can't be used to count final deaths either.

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

## Score as evidence

`PlayerUpdate.score` is weak corroboration only (`realityscoring.py`):

- Kill points reach the killer when the victim respawns, disconnects or the round ends (`updateKillerCount`), not at the kill.
- Commander and squad leaders get 25% of members' positive points.
- Score is clamped at 0.
- Scoring categories can be disabled by config.

Immediate penalties are usable per event: teamkill -8, suicide -8, team damage -4, friendly vehicle destroyed minus vehicle worth.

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
- Bleed is a residual. Its plausibility should be checked against the flag state, since a misclassified event would hide in it.
