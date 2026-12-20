# Downs and deaths

Retired (2026-12-15): replaced by `7-soldier-tickets.md`. Its health-based matching (±1 frame, health -2 to 0) gave way to status changes paired per soldier life.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Game rules: `docs/tickets.md`.

## What to build

Player tracking in `GameState` (team, squad, health, seat) and matching of infantry tickets into `Down` and `Death`, with the one-frame tolerance between events and state handled in one place. Simultaneous final deaths with one ticket become `Unexplained` with candidates (spec: Matching rules).

## Acceptance criteria

- [ ] `GameState` holds live `Player` objects (name, hash, team, squad, health, vehicle and seat) created on `PlayerAdd` and unlinked on `PlayerRemove`; a reused slot gets a fresh object (design: GameState objects)
- [ ] `state.player(id)` resolves a slot id in the current frame's messages to its `Player`
- [ ] Entries hold `PlayerState`s (the frozen value the live `Player` holds, vehicle as id until slice 4) of the involved players taken at capture, with team and squad as of the event
- [ ] A `Kill` with -1 becomes `Down`; `revivable` is False when health went straight to 0
- [ ] Health -2 to 0 within one frame of an unmatched -1 becomes `Death`, recording the downer
- [ ] An outright kill yields `Down(revivable=False)` and `Death` in the same frame
- [ ] A healthy-to-0 drop without a ticket yields no entry
- [ ] Two players reaching 0 in one frame with one ticket yield `Unexplained` with both as candidates
- [ ] `Bleed` is the residual of a diff after its matched known amount, attributed to the team; one message may yield a cause entry plus `Bleed`, and its entries add up to its delta
- [ ] Expected costs are capped at the tickets left, and remaining is clamped at 0
- [ ] The vehicle's part of a vehicle death stays `Unexplained` until slice 4
- [ ] A down's `Tickets` is matched to the `Kill` written right before it. The game writes them in that order (tracker listener priority 1, registered before the game mode's); a mismatch surfaces as `Unexplained`
- [ ] Two final deaths in one state update with two tickets yield two `Death`s; which ticket goes to whom is arbitrary, the times are exact from the `Tickets` messages
- [ ] A `Kill` without a ticket (bugged maps, 0-ticket teams) yields no entry and no error
- [ ] `design.md` attribution table kept as evidence for analyses
- [ ] One test per case from the spec's matching list (down, revive, death same and next frame, outright, healthy to 0, simultaneous, bleed drift)
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Split off

- Downs without a `Kill` message: `2b-downs-without-kill.md`.
- Player fields and the snapshot type: `2c-player-shape.md`.
- Lone -1s with nothing near: `issues/2026-12-14_bug_unmatched-final-deaths.md`.

## Blocked by

Blocked by `1-skeleton.md`

## User stories addressed

- User story 5
- User story 6
- User story 7
- User story 8
- User story 9
- User story 10
- User story 11
- User story 12
- User story 13
- User story 14
- User story 24
- User story 25
- User story 33
- User story 39
- User story 40
- User story 41
