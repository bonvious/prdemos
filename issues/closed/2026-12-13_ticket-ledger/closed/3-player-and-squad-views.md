# Player and squad views

Won't fix: attribution and views are analysis, not library facts. They live with each consumer (notebook, bot); see the Attribution section of `spec.md`. Its fact stories moved to `2-downs-and-deaths.md`.

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder. Game rules: `docs/tickets.md`.

## What to build

A frozen `Attribution` policy object with the spec's defaults, and `by_player()` and `by_squad(at="event"|"end")` views over downs and deaths. Own goals are derived from attacker and victim teams (spec: Attribution defaults).

## Acceptance criteria

- [ ] `Attribution` defaults: shooter credit, final death credited to the downer
- [ ] `by_player(attribution)` returns credit, cost, own goals and net per player
- [ ] `by_squad(at="event")` uses event-time squads; `at="end"` uses end-of-round squads
- [ ] Teamkills and suicides appear as own goals, visible in the other team's head-to-head view
- [ ] Tests: default views, a mid-round squad change under both `at` options, each non-default option changing only its own column
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `2-downs-and-deaths.md`

## User stories addressed

- User story 6
- User story 7
- User story 8
- User story 9
- User story 10
- User story 11
- User story 12
- User story 28
- User story 29
