# Leaving costs a ticket

Retired (2026-12-15): replaced by `7-soldier-tickets.md`. Leaving up or down is one ticket, a `Death(disconnected=True)`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder.

## What to build

A player who disconnects alive or wounded costs their team a ticket, written as a lone -1 with no `Kill`. The ledger already turns a wounded leaver into a status drop and a `Death`. An alive leaver makes no status drop, so their ticket stays `Unexplained`. Make leaving alive a status drop (alive to dead) and match its lone -1 as a `Death` of a player who left, so it is told apart from dying in game.

## Evidence

`scripts/spikes/leaver_tickets.py` on PRTA Falcon 2020, Alliance Yamalia 2026, U777 Burning Sands 2024: alive leavers 18, 11, 15, each with a loss of their team within one frame, and an `Unexplained` -1 of their team within one frame for 15, 11, 15 of them. That is most of the remaining unexplained -1s (25, 14, 28 frames). Wounded leavers are already matched (0 unexplained near).

## Acceptance criteria

- [ ] An alive player leaving is a status drop, like a wounded one
- [ ] Its lone -1 becomes a `Death` marked as leaving (field or cause to decide), not a `Down`
- [ ] Does leaving alive cost one ticket or two (down and death)? Check on the demos before matching
- [ ] `scripts/spikes/leaver_tickets.py` rerun: no `Unexplained` -1 next to an alive leaver
- [ ] Test: an alive player leaves with a lone -1 of their team

## Blocked by

None - can start immediately
