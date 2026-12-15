# Bleed

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Bleed). Game rules: `docs/tickets.md`, Ticket bleed.

## What to build

A residual on top of an explained `Tickets` message becomes `Bleed` only while the team bleeds: the enemy holds its bleed flag, it is not capping it back, and 10 minutes of the round have passed. Each team's bleed flag comes from a table committed as package data, extracted once from the game install's map configs by a script in `scripts/`. A layer missing from the table has no bleed, so its drift shows as `Unexplained`.

## Acceptance criteria

- [ ] `scripts/` holds the extractor: it reads `areaValueTeamN` from every layer's `gameplayobjects.con` in the install and writes the table (format and key settled in `issues/2026-12-15_grill_ledger-implementation.md`, branch 5)
- [ ] The table also carries each flag's capture cost (`enemyTicketLossWhenCaptured`) and the mode's default (`TICKETS_CP`: 30 AAS, 10 skirmish, 0 coop), so `FlagLoss` gets the table cost and drift is split off, as for vehicles
- [ ] The table ships as package data; the library never needs the game installed
- [ ] Demo flags match table flags by position; a demo whose flags do not match fails loudly rather than picking a wrong flag
- [ ] A team bleeds from the `FlagUpdate` where the enemy takes its bleed flag, at least `briefing_time` + 600 s into the demo, until the `FlagUpdate` that neutralizes it
- [ ] A residual on an explained message while the team bleeds becomes a `Bleed` entry; otherwise `Unexplained`
- [ ] A message with no evidence stays whole as `Unexplained`, drift included
- [x] `docs/tickets.md` Ticket bleed fixed: an enemy starting to cap a bleed flag does not start a bleed; recapping one stops it (backlog item)
- [ ] Tests: bleed while the enemy holds the bleed flag, no bleed before 10 minutes, no bleed on an unknown layer
- [ ] README and `docs/tickets.md` updated for what this slice adds

## Blocked by

Blocked by `9-flag-losses.md`

## User stories addressed

- User story 2
- User story 3
- User story 20
