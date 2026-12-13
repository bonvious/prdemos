---
date: 2026-12-13
---

# Area attacks

## Parent spec

`spec.md` in this folder. Rules and rationale: `docs/internals/design/002-ticket-tracking.md`.

## What to build

Commander detection in `GameState` and `AreaAttack` entries for kills with artillery weapons, recording the commander and never credited to a player. Deployable mortar kills stay normal downs credited to the gunner.

## Acceptance criteria

- [ ] `GameState` marks the commander (squad 0 with the leader flag)
- [ ] An area-attack weapon constant covers artillery only, not deployable mortars
- [ ] A `Kill` with an artillery weapon becomes `AreaAttack` with the commander; its final death is still a `Death`
- [ ] Player views never credit area attacks
- [ ] Tests: commander detection, an artillery kill vs. a mortar kill
- [ ] README and design doc updated for what this slice adds

## Blocked by

Blocked by `2-downs-and-deaths.md`

## User stories addressed

- User story 25
- User story 26
- User story 27
