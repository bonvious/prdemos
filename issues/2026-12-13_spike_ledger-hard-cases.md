# Spike: ledger hard cases

Slice 11 of the ticket ledger spec, split out when the rest of the spec closed.

## Parent spec

`issues/closed/2026-12-13_ticket-ledger/spec.md`. Design: `design.md` beside it (Mechanism, Known gaps). Open question: `issues/closed/2026-12-15_grill_ledger-implementation.md`, branch 4.

## What to build

Decide, from pub numbers, which rare soldier cases earn a rule. Slice 7 leaves them `Unexplained` with candidates and counts them on 50 pub demos.

## Cases

- A ticket whose kind is certain but whose victim is not (several changes of one kind, fewer tickets): `Death` or `Down` with `victim` None and `candidates`, or `Unexplained` as now. Where `candidates` would live on `Down` and `Death`.
- A down written with health 0 reads as dead, so its later death ticket is `Unexplained` (`dev/facts.md`); the ticket count in its frame could tell it apart.
- Status changes left without a ticket outside round end.

## Pub counts

50 newest Alliance AAS rounds (2026-12-03 to 2026-12-09, Talbisah left out), run 2026-12-16 with vehicles, flags and bleed traced. Every round's entries add up to its `Tickets` messages, with no errors. About 45,300 entries: `Down` 23,450, `Death` 19,344, `VehicleLoss` 1,793, `Bleed` 325 (13 rounds), `FlagLoss` 77, `Unexplained` 298 (0.66%).

- Victim uncertain: 238 -1 tickets `Unexplained` with candidates, about 5 a round. 235 uncharged losses were offered to them (178 `Death`, 57 `Down`).
- -1 tickets with no candidates: 30. Health-0 downs are among them, and so are losses of vehicles nobody entered, which the tracker never writes (backlog).
- Status changes left without a ticket outside round end, never offered to one: 45 `Death`, 36 `Down`, plus 3 `VehicleLoss`. About 1.7 a round.
- `Unexplained` below -1: 19, most on Fields of Kassel 64 (8), Icebreaker 64 (4) and Dovre 64 (3): missed bleed or an untraced cost. Kassel's were bleed from round start on the old bleed system; since 2026-12-16 the ledger knows those layers, and 7 of the 8 are `Bleed` now.
- `Unexplained` 0: 11, all in the frame where the team reached 0, after its last ticket. Messages the game still writes there, capped at 0. Not a case.

## Acceptance criteria


- [x] Slice 7's pub counts written here
- [ ] Each case decided in the implementation grill, or closed as not worth a rule
- [ ] Decided rules implemented with a test each

## Blocked by

Blocked by `7-soldier-tickets.md`

## User stories addressed

- User story 4
- User story 5
