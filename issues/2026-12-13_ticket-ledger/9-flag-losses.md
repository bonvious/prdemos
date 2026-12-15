# Flag losses

Replaces `5-flag-losses.md`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Mechanism, Entries). Game rules: `docs/tickets.md`.

## What to build

Flag ownership in `GameState` from `FlagList` and `FlagUpdate`, and `FlagLoss` entries in `_TicketTracer`: a flag ticket pairs with its `FlagUpdate` in the same frame, written after the ticket. The pairing is by message order, so it is decided in `_read`, with no pending queue. No cappers are named.

## Acceptance criteria

- [ ] `GameState` holds each flag's id, owner, position and radius; `FlagList` resent mid-demo (a client connecting) refreshes them
- [ ] The tracer remembers last frame's owners, as it does statuses
- [ ] A ticket with a `FlagUpdate` of that team's flag later in the same frame becomes `FlagLoss` with the observed delta
- [ ] Which transition carries the ticket (neutralize or capture, `ControlPointChangedOwner` in `realityflags.py`) is checked in code and on pub demos, and written in `docs/tickets.md`
- [ ] `FlagLoss` names no cappers
- [ ] Tests: a flag loss, a flag change without a ticket
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `7-soldier-tickets.md`

## User stories addressed

- User story 18
- User story 19
- User story 35
