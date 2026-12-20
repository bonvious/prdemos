# Ledger skeleton

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Game rules: `docs/tickets.md`.

## What to build

A minimal frame-based `GameState` and an eager `prd.tickets.ledger(demo)` that turns every `Tickets` message into one entry. No causes are matched yet: every change becomes `Unexplained` with the whole difference from the previous message, since bleed can only be split off once a cause gives the discrete amount (slice 2). This fixes the entry base type and the capture/match seams that later slices extend (spec: Modules, Ledger construction, Entry types).

## Acceptance criteria

- [ ] `GameState.advance()` yields each step's messages as a tuple; the state exposes `frame` and `time` in seconds; no `Frame` type
- [ ] `ledger(demo)` returns a `Ledger` with one entry per `Tickets` message
- [ ] Entries are frozen, slotted, keyword-only dataclasses carrying frame, time, team, delta and remaining
- [ ] Internal assertion: entries sum to each team's start-to-end ticket change
- [ ] An insurgency, a skirmish and an AAS demo run without crashing
- [ ] Tests on synthetic message streams: a discrete change becoming `Unexplained`
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

None - can start immediately

## User stories addressed

- User story 1
- User story 2
- User story 3
- User story 4
- User story 20
- User story 26
- User story 27
- User story 28
- User story 29
- User story 30
- User story 31
- User story 32
- User story 36
- User story 37
- User story 38
