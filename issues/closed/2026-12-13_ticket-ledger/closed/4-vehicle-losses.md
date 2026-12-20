# Vehicle losses

Retired (2026-12-15): replaced by `8-vehicle-losses.md`, which pairs with `VehicleDestroyed` in the same frame on the tracer.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Game rules: `docs/tickets.md`.

## What to build

Vehicle tracking in `GameState` (team, type, occupants) and `VehicleLoss` entries using the observed delta. The vehicle cost table is checked against the game's vehicle type map. Everyone inside dies, and they are recorded as `casualties` with seat number and seat name, so any reading (seat 0, crew vs passengers) is possible.

## Acceptance criteria

- [ ] `GameState` snapshots hold each vehicle's team, type and occupants with seats
- [ ] `VehicleDestroyed` of a team's vehicle with a matching ticket becomes `VehicleLoss` with everyone inside as `casualties`; wrecks are skipped
- [ ] `VehicleLoss` records the shooter, the casualties as frozen player copies with seats, and `last_driver`
- [ ] `GameState` vehicles keep `last_driver` (last player in seat 0) after they get out
- [ ] Cost patterns checked against the game's vehicle type map
- [ ] Tests: a vehicle loss with casualties, an empty vehicle loss with `last_driver`, a wreck
- [ ] Real-demo check: in a multi-occupant vehicle kill, every casualty gets `Down(revivable=False)` and `Death` in the loss frame
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `2-downs-and-deaths.md`

## User stories addressed

- User story 15
- User story 16
- User story 17
- User story 34
- User story 42
