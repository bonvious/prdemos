# Ledger skeleton

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Game rules: `docs/tickets.md`.

## What to build

A minimal frame-based `GameState` and an eager `prd.tickets.ledger(demo)` that turns every `Tickets` message into one entry. No causes are matched yet: every change becomes `Unexplained` with the whole difference from the previous message, since bleed can only be split off once a cause gives the discrete amount (slice 2). `by_team()` sums the entries per team. This fixes the entry base type, the capture/match seams and the view row shape that later slices extend (spec: Modules, Ledger construction, Entry types).

## Acceptance criteria

- [ ] `GameState.frames()` yields frames with messages, index and time in seconds
- [ ] `ledger(demo)` returns a `Ledger` with one entry per `Tickets` message
- [ ] Entries are frozen, slotted, keyword-only dataclasses carrying frame, time, team, delta and remaining
- [ ] `by_team()` returns frozen rows summed by cause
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
- User story 24
- User story 30
- User story 31
- User story 32
- User story 33
- User story 34
- User story 35
- User story 36
- User story 40
- User story 41
- User story 42
