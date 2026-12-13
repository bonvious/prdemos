---
date: 2026-12-13
---

# Ledger skeleton

## Parent spec

`spec.md` in this folder. Rules and rationale: `docs/internals/design/002-ticket-tracking.md`.

## What to build

A minimal frame-based `GameState` and an eager `prd.tickets.ledger(demo)` that turns every `Tickets` message into one entry. No causes are matched yet: drift between messages becomes `Bleed`, every discrete change becomes `Unexplained`. `by_team()` sums the entries per team. This fixes the entry base type, the capture/match seams and the view row shape that later slices extend (spec: Modules, Ledger construction, Entry types).

## Acceptance criteria

- [ ] `GameState.frames()` yields frames with messages, index and time in seconds
- [ ] `ledger(demo)` returns a `Ledger` with one entry per `Tickets` message, plus `Bleed` entries for drift
- [ ] Entries are frozen, slotted, keyword-only dataclasses carrying frame, time, team, delta and remaining
- [ ] `by_team()` returns frozen rows summed by cause
- [ ] Internal assertion: entries sum to each team's start-to-end ticket change
- [ ] An insurgency, a skirmish and an AAS demo run without crashing
- [ ] Tests on synthetic message streams: bleed drift, a discrete change becoming `Unexplained`
- [ ] README and design doc updated for what this slice adds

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
