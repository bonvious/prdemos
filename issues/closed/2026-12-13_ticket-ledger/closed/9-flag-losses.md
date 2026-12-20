# Flag losses

Replaces `5-flag-losses.md`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Mechanism, Entries). Game rules: `docs/tickets.md`.

## What to build

Flag ownership in `GameState` from `FlagList` and `FlagUpdate`, and `FlagLoss` entries in `_TicketTracer`: a flag ticket is the losing team's `Tickets` message right before a capture's `FlagUpdate`. The pairing is by message order, so it is decided in `_read`, with no pending queue. No cappers are named. A flag keeps `last_owner`, the team that held it before it last went neutral (decided 2026-12-15): the game charges that team when the other one captures, so the rule needs no memory in the tracer. The `FlagLoss` takes the observed delta until slice 10's map-config table carries each flag's cost.

## Acceptance criteria

- [x] `GameState` holds each flag's id, owner, last owner, position and radius. `FlagList` is written to the demo only once, so no refresh is needed
- [x] A ticket right before a capture's `FlagUpdate`, of the flag's `last_owner`, becomes `FlagLoss` with the observed delta. A capture the rule says costs tickets, with no ticket right before it, goes to `Ledger.uncharged`
- [x] Which transition carries the ticket (neutralize or capture, `ControlPointChangedOwner` in `realityflags.py`) is checked in code and on pub demos, and written in `docs/tickets.md`: the capture, 13 of 13 on four demos
- [x] `FlagLoss` names no cappers
- [x] Tests: a flag loss, a flag change without a ticket (free captures, and a charged one with no ticket). Real demos: 10 of 10 flag tickets paired on four pub demos, none uncharged
- [x] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `7-soldier-tickets.md`

## User stories addressed

- User story 18
- User story 19
- User story 35
