# Bleed

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Bleed). Game rules: `docs/tickets.md`, Ticket bleed.

## What to build

A residual on top of an explained `Tickets` message becomes `Bleed` while the team bleeds, otherwise `Unexplained`. The demo carries neither area values nor which flags are mains, so bleed is judged from flag ownership at each of the team's `Tickets` messages: from 10 minutes into the round, a team bleeds when every flag but its mains is the enemy's, a neutral flag the enemy held before counting as the enemy's. Mains are each team's flags at round start with the smallest radius, ties included. A flag table from the map configs was planned and deferred to `issues/backlog.md` (grill branch 5).

## Acceptance criteria

- [x] `FlagLoss` is charged the mode's cost (30 AAS, 10 skirmish) and drift is split off, as for vehicles
- [x] Mains are each team's smallest-radius flags at round start, ties included; checked on Beirut, Adak, Vadso City, Belyaevo Alternative and the Falklands
- [x] A team bleeds when every flag but its mains is the enemy's, at least `briefing_time` + 600 s into the demo; holding a flag again stops it
- [x] A residual on an explained message while the team bleeds becomes a `Bleed` entry; otherwise `Unexplained`
- [x] A message with no evidence stays whole as `Unexplained`, drift included
- [x] A ticket without its `Kill` is a soldier's at -1, or more while the team bleeds
- [x] `docs/tickets.md` Ticket bleed fixed: an enemy starting to cap a bleed flag does not start a bleed; recapping one stops it (backlog item)
- [x] Tests: bleed once the enemy holds every flag but the main, no bleed before 10 minutes, none while a flag the enemy never held is neutral, a flag neutralized back still counts, holding a flag again stops it, tied mains
- [x] Missed bleed cases recorded in `issues/backlog.md` (flag table item)
- [x] README, `docs/tickets.md` and `docs/api/tickets.md` updated for what this slice adds
- [x] Coop dropped: not supported

## Blocked by

Blocked by `9-flag-losses.md`

## User stories addressed

- User story 2
- User story 3
- User story 20
