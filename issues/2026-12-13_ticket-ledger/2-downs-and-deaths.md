---
date: 2026-12-13
---

# Downs and deaths

## Parent spec

`spec.md` in this folder. Rules and rationale: `docs/internals/design/002-ticket-tracking.md`.

## What to build

Player tracking in `GameState` (team, squad, health, seat) and matching of infantry tickets into `Down` and `Death`, with the one-frame tolerance between events and state handled in one place. Simultaneous final deaths with one ticket become `Unexplained` with candidates (spec: Matching rules).

## Acceptance criteria

- [ ] `GameState` snapshots hold each player's team, squad, health and seat
- [ ] A `Kill` with -1 becomes `Down`; `revivable` is False when health went straight to 0
- [ ] Health -2 to 0 within one frame of an unmatched -1 becomes `Death`, recording the downer
- [ ] An outright kill yields `Down(revivable=False)` and `Death` in the same frame
- [ ] A healthy-to-0 drop without a ticket yields no entry
- [ ] Two players reaching 0 in one frame with one ticket yield `Unexplained` with both as candidates
- [ ] Player entries carry the squads of involved players at event time
- [ ] The health field docstring documents -2, 0 and -128
- [ ] One test per case from the spec's matching list (down, revive, death same and next frame, outright, healthy to 0, simultaneous)
- [ ] README and design doc updated for what this slice adds

## Blocked by

Blocked by `1-skeleton.md`

## User stories addressed

- User story 5
- User story 13
- User story 14
- User story 15
- User story 16
- User story 17
- User story 37
- User story 43
- User story 44
- User story 45
