---
date: 2026-12-13
---

# Flag losses

## Parent spec

`spec.md` in this folder. Rules and rationale: `docs/internals/design/002-ticket-tracking.md`.

## What to build

Flag tracking in `GameState` (owner, neutralize history) and `FlagLoss` entries for a neutralize followed by capture by the other team, using the observed delta. Counted as a team total.

## Acceptance criteria

- [ ] `GameState` snapshots hold each flag's owner and neutralize history
- [ ] Neutralize then capture by the other team with a matching ticket becomes `FlagLoss` with the observed delta
- [ ] A neutralize alone yields no entry
- [ ] `by_team()` shows flag losses as a team total
- [ ] Tests: neutralize then capture, neutralize alone
- [ ] README and design doc updated for what this slice adds

## Blocked by

Blocked by `1-skeleton.md`

## User stories addressed

- User story 22
- User story 23
- User story 39
