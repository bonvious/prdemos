# Vehicle losses

Replaces `4-vehicle-losses.md`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Mechanism, Entries). Game rules: `docs/tickets.md`.

## What to build

`VehicleLoss` causes in `_TicketTracer`: a vehicle ticket is the team's `Tickets` message right after its `VehicleDestroyed`. Like a `Kill`, the pairing is by message order, so it is decided in `_read`; a vehicle loss never joins the pending queue, which stays for soldier status changes. `VehicleLoss` has its own `frame` and `time`, as `Down` does, so a loss no ticket charged can stand alone in `Ledger.uncharged`. The entry is charged the game's table cost, and bleed folded into the same message is split off as drift (decided 2026-12-15); custom ticket costs are not supported. Everyone inside is recorded in `vehicle.occupants` with seats, so any reading (seat 0, crew, whole vehicle) stays possible.

## Acceptance criteria

- [x] `GameState` vehicles hold team, type and occupants with seats, and keep `last_driver` (last player in seat 0) after they get out
- [x] A ticket right after a `VehicleDestroyed` of that team's costed vehicle becomes `VehicleLoss` with the shooter and the vehicle's snapshot (`occupants`, `last_driver`); wrecks, free vehicles and vanished vehicles are skipped
- [x] A costed `VehicleDestroyed` with no ticket right after it, outside the round's ending, goes to `Ledger.uncharged`: `Uncharged.loss` widens to `VehicleLoss`. Listed always, as for soldiers, since it means something went off
- [x] A delta bigger than the table cost is split: the table cost on the `VehicleLoss`, the rest an `Unexplained` drift entry before it
- [x] Every casualty gets `Down(revivable=False)` and `Death` in the loss frame, through the soldier path
- [x] Tests: a vehicle loss with casualties, an empty vehicle with `last_driver`, a wreck, a costed vehicle loss with no ticket, a vanished vehicle, a drift split
- [x] Real-demo check on pub demos (`scripts/spikes/vehicle_ledger_check.py`, four demos): no loss bigger than -1 is left `Unexplained` when a `VehicleDestroyed` is in its frame; count costed `VehicleDestroyed` with no ticket before the round starts ending. A vehicle loss never waits (`scripts/spikes/big_loss_evidence.py`: ticket in the same frame, after the message, 135 of 135 on three demos), so that count is expected to be 0. Result: 0 everywhere except 4 on Saaremaa 2025-02-13, all bleed folded into vehicle tickets during the bleed-out and now split off as drift; 0 costed losses uncharged outside the round's ending
- [x] README, `docs/tickets.md` and `docs/api/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `7-soldier-tickets.md`

## User stories addressed

- User story 15
- User story 16
- User story 17
- User story 34
- User story 42
