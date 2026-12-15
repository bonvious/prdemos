# Downs without a Kill message

Retired (2026-12-15): replaced by `7-soldier-tickets.md`. A down without a `Kill` is an up to down status change like any other.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Evidence: `issues/2026-12-14_bug_unmatched-final-deaths.md`, Findings.

## What to build

The tracker writes no `Kill` when the game knows no attacker, but the game still takes the soldier ticket. Such a down is a lone -1 plus a health change of a player of that team from alive to wounded or 0. Match it as a `Down` with `attacker=None`, and put the player in the downed set so their later true death matches too.

## Acceptance criteria

- [x] A lone -1 is matched to either a true death (wounded to 0 of a downed player) or a down without a `Kill` (alive to wounded or 0, within one frame)
- [x] A `Kill`'s own victim's health change is not available to a down without a `Kill`
- [x] `Down.attacker` is None both when the `Kill`'s attacker slot was empty and when there was no `Kill`; documented as "attacker unknown"
- [x] A down without a `Kill` is revivable unless health went straight to 0
- [x] Several in one frame pair by earliest health change (design.md)
- [ ] `scripts/spikes/same_frame_deaths.py` rerun on the three demos: the "a down with no Kill message" and "unexplained skip" rows are gone or explained
- [x] `_HealthDrop` renamed `_StatusDrop`, docstring: a step down in life state (alive to wounded, wounded to dead, alive to dead, wounded player leaving)
- [ ] Tests: a down without a `Kill`, and its later true death
- [x] `docs/tickets.md` mentions downs without a `Kill`

## Blocked by

`2-downs-and-deaths.md`
