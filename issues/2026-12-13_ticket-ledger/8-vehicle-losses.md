# Vehicle losses

Replaces `4-vehicle-losses.md`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Mechanism, Entries). Game rules: `docs/tickets.md`.

## What to build

`VehicleLoss` causes in `_TicketTracer`: a vehicle ticket pairs with its `VehicleDestroyed` in the same frame, written before the ticket. Like a `Kill`, the pairing is by message order, so it is decided in `_read`; a vehicle loss never joins the pending queue, which stays for soldier status changes. `VehicleLoss` has its own `frame` and `time`, as `Down` does, so a loss no ticket charged can stand alone in `Ledger.uncharged`. The cost is checked against the game's vehicle cost table, never used to pair; custom ticket costs are not supported. Everyone inside is recorded as `casualties` with seats, so any reading (seat 0, crew, whole vehicle) stays possible.

## Acceptance criteria

- [ ] `GameState` vehicles hold team, type and occupants with seats, and keep `last_driver` (last player in seat 0) after they get out
- [ ] A ticket with a `VehicleDestroyed` of that team's vehicle earlier in the same frame becomes `VehicleLoss` with the shooter, `casualties` and `last_driver`; wrecks are skipped
- [ ] A costed `VehicleDestroyed` with no ticket after it in its frame, outside the round's ending, goes to `Ledger.uncharged`: `Uncharged.loss` widens to `VehicleLoss`. Listed always, as for soldiers, since it means something went off
- [ ] A cost that differs from the table is reported by the check, not repaired
- [ ] Every casualty gets `Down(revivable=False)` and `Death` in the loss frame, through the soldier path
- [ ] Tests: a vehicle loss with casualties, an empty vehicle with `last_driver`, a wreck, a costed vehicle loss with no ticket
- [ ] Real-demo check on pub demos: no loss bigger than -1 is left `Unexplained` when a `VehicleDestroyed` is in its frame; count costed `VehicleDestroyed` with no ticket before the round starts ending. A vehicle loss never waits (`scripts/spikes/big_loss_evidence.py`: ticket in the same frame, after the message, 135 of 135 on three demos), so that count is expected to be 0
- [ ] README, `docs/tickets.md` and `docs/api/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `7-soldier-tickets.md`

## User stories addressed

- User story 15
- User story 16
- User story 17
- User story 34
- User story 42
