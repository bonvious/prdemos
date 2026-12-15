# Area attacks

Retired (2026-12-15): an area attack is a weapon like any other, so its `Kill` makes a normal `Down`; crediting it is an analysis rule. User stories 21-23 are superseded.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Game rules: `docs/tickets.md`.

## What to build

Commander detection in `GameState` and `AreaAttack` entries for kills with artillery weapons, recording the commander and never credited to a player. Deployable mortar kills stay normal downs credited to the gunner.

## Acceptance criteria

- [ ] `GameState` marks the commander (squad 0 with the leader flag)
- [ ] An area-attack weapon constant covers artillery only, not deployable mortars
- [ ] A `Kill` with an artillery weapon becomes `AreaAttack` with the commander; its final death is still a `Death`
- [ ] An artillery kill yields no `Down`
- [ ] Tests: commander detection, an artillery kill vs. a mortar kill
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `2-downs-and-deaths.md`

## User stories addressed

- User story 21
- User story 22
- User story 23
