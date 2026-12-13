---
date: 2026-12-13
---

# Vehicle losses

## Parent spec

`spec.md` in this folder. Rules and rationale: `docs/internals/design/002-ticket-tracking.md`.

## What to build

Vehicle tracking in `GameState` (team, type, crew) and `VehicleLoss` entries using the observed delta. The vehicle cost table is checked against the game's vehicle type map. Views charge the loss to seat 0 by default, with a crew-shared alternative in `Attribution`.

## Acceptance criteria

- [ ] `GameState` snapshots hold each vehicle's team, type and crew
- [ ] `VehicleDestroyed` of a team's vehicle with a matching ticket becomes `VehicleLoss` with the full crew; wrecks are skipped
- [ ] Vehicle kills are credited to the shooter
- [ ] `Attribution` offers seat 0 (default) and crew-shared vehicle loss cost
- [ ] Cost patterns checked against the game's vehicle type map
- [ ] Tests: a vehicle loss with crew, a wreck, crew-shared policy changing only vehicle cost
- [ ] README and design doc updated for what this slice adds

## Blocked by

Blocked by `3-player-and-squad-views.md`

## User stories addressed

- User story 18
- User story 19
- User story 20
- User story 21
- User story 38
- User story 46
