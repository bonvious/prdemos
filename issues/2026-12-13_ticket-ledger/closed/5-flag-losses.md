# Flag losses

Retired (2026-12-15): replaced by `9-flag-losses.md`, which pairs with `FlagUpdate` in the same frame on the tracer; bleed moved to `10-bleed.md`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Game rules: `docs/tickets.md`.

## What to build

Flag tracking in `GameState` (owner, neutralize history) and `FlagLoss` entries for a neutralize followed by capture by the other team, using the observed delta. No cappers are named.

## Acceptance criteria

- [ ] `GameState` snapshots hold each flag's owner and neutralize history
- [ ] Neutralize then capture by the other team with a matching ticket becomes `FlagLoss` with the observed delta
- [ ] A neutralize alone yields no entry
- [ ] `FlagLoss` names no cappers
- [ ] Tests: neutralize then capture, neutralize alone
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `1-skeleton.md`

## User stories addressed

- User story 18
- User story 19
- User story 35
