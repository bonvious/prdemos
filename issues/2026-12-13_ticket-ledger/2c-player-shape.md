# Player shape

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder.

## What to build

Settle how a player is represented in the live state and in ledger entries, and tidy the `Player` fields.

## Decisions to make

- Snapshot type. If state objects hold only ids (vehicle, squad) and plain values, a copy of `Player` describes its moment truthfully, and a separate `PlayerSnapshot` class is not needed. Remaining difference: copies are mutable and `Player` compares by identity. Options: keep `PlayerSnapshot` (frozen, fields listed twice); entries hold copies of `Player`; one frozen `Player` replaced on every change.
- Guiding principle: entity versus value (Evans, Domain-Driven Design). The live `Player` is an entity: it has identity and changes. A snapshot is a value: a fact about a past moment, immutable, compared by content. Two types keep that distinction visible; copies of the entity blur it. Counter-weight: fewer types, simpler to read.
- Vehicle field name: one value, None on foot, holding vehicle id, seat number and seat name. Candidates: `vehicle: VehicleSeat | None` (mirrors the protocol's `r.vehicle`), `seat: Seat | None`, `occupies`, `seated`.
- Whatever the type, the snapshot carries the same fields as `Player`, score counters included, so the two read the same.

## Acceptance criteria

- [ ] Snapshot type decided and written in `design.md`
- [ ] Snapshot mirrors every `Player` field, score counters included
- [ ] Vehicle and seat as one value (name per the decision above), None on foot, instead of three loose fields
- [ ] Health comment: 0-100 alive, -2 wounded, 0 no soldier (dead or not spawned yet), -128 game gave no value
- [ ] `_update` copies every field with an explicit `if ... is not None`, no `getattr`/`setattr` loop, so the type checker sees each field
- [ ] README game state section notes that `Player.id` is the current slot, reused after the player leaves

## Blocked by

None - can start immediately
