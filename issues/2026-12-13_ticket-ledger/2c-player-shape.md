# Player shape

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder.

## What to build

Settle how a player is represented in the live state and in ledger entries, and tidy the `Player` fields.

## Decisions to make

- Snapshot type. If state objects hold only ids (vehicle, squad) and plain values, a copy of `Player` describes its moment truthfully, and a separate `PlayerSnapshot` class is not needed. Remaining difference: copies are mutable and `Player` compares by identity. Options: keep `PlayerSnapshot` (frozen, fields listed twice); entries hold copies of `Player`; one frozen `Player` replaced on every change.
- Guiding principle: entity versus value (Evans, Domain-Driven Design). The live `Player` is an entity: it has identity and changes. A snapshot is a value: a fact about a past moment, immutable, compared by content. Two types keep that distinction visible; copies of the entity blur it. Counter-weight: fewer types, simpler to read.
- Vehicle field name: one value, None on foot, holding vehicle id, seat number and seat name. Candidates: `vehicle: VehicleSeat | None` (mirrors the protocol's `r.vehicle`), `seat: Seat | None`, `occupies`, `seated`.
- Reconnects. A person is their name: unique among connected players, kept across reconnects, and the game restores their score. The ledger already keys players by name. `GameState` still makes a new `Player` on reconnect, so a held reference stops updating. Agreed (2026-12-14): reuse the same `Player` object when a name reconnects, so identity is the person and `is` compares people. How: `PlayerRemove` drops the player from `players` (which stays "connected now", as in the tracker viewer) and keeps it in a by-name dict of everyone seen; `PlayerAdd` with a known name takes it back and sets the new slot id. Rejected: a `connected` flag in `players`, since every consumer would have to filter it. Checked: the first `PlayerUpdate` after a reconnect is a diff against the tracker's fresh defaults, not a full record (see facts.md), so a reused `Player` must hold those defaults when it rejoins. Decided: on disconnect, set what the game does to a leaving player (health 0, on foot, out of the squad), so a held reference tells the truth while they are away; on reconnect, reset every field to the defaults, since a restored score of 0 or a squadless rejoin writes nothing.
- Field defaults. The tracker's diff base is 0 for team, squad, health and the score counters, so a field never written means 0, not unknown. `Player` defaults these to None. Decided: default to the tracker's values, which removes None from these fields and makes "new player" and "reset on reconnect" the same state.
- Whatever the type, the snapshot carries the same fields as `Player`, score counters included, so the two read the same.

## Snapshot type comparison (2026-12-14)

Options:

- A. Two classes: live `Player` (mutable) and frozen `PlayerSnapshot`, fields listed in both. Current code.
- B. One class: entries hold `copy.copy(player)`.
- C. One frozen `Player`, replaced in `GameState` on every change; no live object.
- D. Entity holding a value: frozen `PlayerState` with every field (name and slot included); the live `Player` holds `state: PlayerState`, replaced on every change. A snapshot is just `p.state`. Evans's "entity with value-object attributes".

Considerations, most important first:

| # | Consideration | A | B | C | D |
|---|---|---|---|---|---|
| 1 | A past entry can never change after the fact | yes, frozen | no, copies are mutable | yes | yes |
| 2 | A held live reference stays current and `is` compares people (just built for reconnects) | yes | yes | no, every change is a new object | yes |
| 3 | Live links (slice 4: `p.vehicle` as a Vehicle object) stay out of past entries | yes, snapshot holds ids | no, a copy shares the live Vehicle, which keeps changing | n/a | yes, links live on `Player`, ids in `PlayerState` |
| 4 | Fields listed once (DRY): adding a field touches one place | no: `Player`, `PlayerSnapshot`, `PlayerSnapshot.of`, `_reset` (4 places; a parity test can catch drift) | yes | yes | yes; `_reset` becomes one assignment of a fresh state |
| 5 | Short access for analysts | `p.health` | `p.health` | `p.health` | `p.state.health` |
| 6 | The type says live or past | yes | no | n/a | yes |
| 7 | Snapshots of one moment compare equal (tests) | yes | no, `eq=False` | yes | yes |
| 8 | Cost | a snapshot per drop | a copy per drop | an object per update (~70k a demo) | an object per update record, same as C |

Ids and lookup (raised earlier): `Player` holds only ids (vehicle id, not a Vehicle object) and analysts look up live objects through `GameState` in O(1). This is not a fifth option but a choice inside each: it removes B's failure on 3, and makes 3 a non-issue for A and D. It does not fix B on 1 or 7, since copies stay mutable and compare by identity. Cost: `state.vehicle(p.vehicle.id)` instead of `p.vehicle`.

Cost of D, measured (Alliance Yamalia 2026): 1.46M `PlayerUpdate` records, of which 43k change a `Player` field (the rest are position, ping and the like). Building a new state for each takes 0.07 s with a direct constructor call, 0.14 s with `dataclasses.replace`, against 7.4 s to read the demo. Negligible.

B fails 1, 3 and 7. C fails 2, which we just decided we want. That leaves A against D: D wins on 4 and loses on 5.

Recommendation: D. It removes the duplication without giving up anything from 1-3, and the longer access path is the price. If `p.state.health` reads too clumsy, A plus a test that `PlayerSnapshot` and `Player` have the same fields.

Decided (2026-12-14): D. Done: `PlayerState` replaces `PlayerSnapshot`, `_reset` is gone, `PlayerSnapshot.of` is gone. Spike with data: `scripts/spikes/player_state_cost.py`. Ledger counts unchanged on the three demos.

Reversed (2026-12-15): A, the fallback above. Live links decided it: `player.vehicle` is to be the live `Vehicle` (slice 8), which a frozen value can't hold, so a live object holds the link and the snapshot holds the id and seat. With D that fact would be stored twice, on `Player` and in `player.state`. A also gives `p.health`. The duplication is checked by a test that both classes have the same fields, every one carried; `Player.snapshot()` is cached until a field changes, so taking one each frame costs what D's state did. `PlayerState` is now `PlayerSnapshot` again.

## Acceptance criteria

- [x] Snapshot type decided and written in `design.md`: D, entity holding a frozen `PlayerState`
- [x] Snapshot mirrors every `Player` field, score counters included
- [x] Vehicle and seat as one value as `vehicle: VehicleSeat | None`, None on foot, instead of three loose fields
- [x] Health comment: 0-100 alive, -2 wounded, 0 no soldier (dead or not spawned yet), -128 game gave no value
- [x] `_update` copies every field with an explicit `if ... is not None`, no `getattr`/`setattr` loop, so the type checker sees each field
- [x] README game state section notes that `Player.id` is the current slot, reused after the player leaves
- [x] `Player` fields default to the tracker's values (0), not None
- [x] Disconnect clears soldier, vehicle and squad; team and counters stay
- [x] Reconnect brings back the same `Player`, reset to a new player's state; `GameState.everyone` lists departed players too
- [x] Ledger keeps a leaver's snapshot from their last frame, since leaving clears the live `Player`
- [x] Tests: leaving, reconnect identity and reset, reset covers every field. Ledger counts unchanged on PRTA Falcon, Alliance Yamalia, U777 Burning Sands (10, 25 and 17 reconnects)

## Blocked by

None - can start immediately
