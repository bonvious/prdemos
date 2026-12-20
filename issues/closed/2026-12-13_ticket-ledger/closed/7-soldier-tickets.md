# Soldier tickets on the tracer

Replaces `2-downs-and-deaths.md`, `2b-downs-without-kill.md` and `2d-leavers.md`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Mechanism, Matching rules). Decisions: `issues/2026-12-14_grill_ledger-mechanism.md`, `issues/2026-12-15_grill_ledger-implementation.md`.

## What to build

Replace the capture/match code in `tickets.py` with `_TicketTracer`, one pass over `GameState.advance()` per soldier life, for the soldier path only: `Down`, `Death` (leavers included) and `Unexplained`. Vehicle and flag tickets stay `Unexplained` until slices 8 and 9; bleed is unknown until slice 10, so drift is `Unexplained` and a ticket without its `Kill` charges a loss only when it is exactly -1. Ambiguous tickets stay `Unexplained` with candidates; hard cases are slice 11.

## Acceptance criteria

- [x] `ledger(demo)` is the only public entry: it returns `_TicketTracer(messages).trace()`, a frozen `Ledger`. The tracer is private, builds its own `GameState` and owns the frame loop
- [x] Per frame the tracer compares each player's `status` with the previous frame, keyed by nick; a remembered nick no longer in `players` has left
- [x] up to down with its -1 in the same frame becomes `Down`, with attacker and weapon from the `Kill` of that victim in the same frame, attacker None without one
- [x] up to dead becomes `Down(revivable=False)` and `Death`
- [x] down to dead becomes `Death` with who downed them; its ticket comes in the change's frame or up to 2 frames later
- [x] up or down to disconnected becomes `Death(disconnected=True)`, the victim as of the frame before leaving, `downer` set if they were down; dead to disconnected yields nothing
- [x] A ticket right after a `Kill` goes to that `Kill`'s victim
- [x] When tickets and changes do not pair one to one, the ticket is `Unexplained` with its team and candidates
- [x] A ticket is final at the end of its frame; entries come out in ticket position order (frame, message index), no sort
- [x] A loss no ticket charges within 2 frames, or before the demo ends, is listed in `Ledger.uncharged`, except losses whose ticket could have fallen after a team's first `Tickets` at 0 or below, when the game takes none
- [x] The entries of one `Tickets` message add up to its delta; costs are capped at the tickets the team had left
- [x] Deleted: `_Capture`, `_KillFact`, `_StatusDrop`, `_TicketsReading`, `_match`, `WOUNDED` and their helpers; the "bleed window" wording in the `tickets.py` docstrings
- [x] Tests through `ledger()` on synthetic frames, one per rule above
- [x] Run on 50 pub AAS demos, newest first, without event or one-life demos: per-team sums equal the `Tickets` messages; changes left without a ticket and tickets with more candidates than tickets are counted and written into slice 11 (done 2026-12-16 with slices 8-10 in: 50 Alliance rounds 2026-12-03 to 12-09, sums equal in all; counts in `11-hard-cases.md`)
- [x] README and `docs/tickets.md` updated for what this slice changes

## Blocked by

None - can start immediately

## User stories addressed

- User story 1
- User story 2
- User story 3
- User story 4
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
- User story 26
- User story 30
- User story 39
- User story 40
