# Hard cases

## Parent spec

`spec.md` in this folder. Design: `design.md` in this folder (Mechanism, Known gaps). Open question: `issues/2026-12-15_grill_ledger-implementation.md`, branch 4.

## What to build

Decide, from pub numbers, which rare soldier cases earn a rule. Slice 7 leaves them `Unexplained` with candidates and counts them on 50 pub demos.

## Cases

- A ticket whose kind is certain but whose victim is not (several changes of one kind, fewer tickets): `Death` or `Down` with `victim` None and `candidates`, or `Unexplained` as now. Where `candidates` would live on `Down` and `Death`.
- A down written with health 0 reads as dead, so its later death ticket is `Unexplained` (`docs/internals/facts.md`); the ticket count in its frame could tell it apart.
- Status changes left without a ticket outside round end.

## Acceptance criteria

- [ ] Slice 7's pub counts written here
- [ ] Each case decided in the implementation grill, or closed as not worth a rule
- [ ] Decided rules implemented with a test each

## Blocked by

Blocked by `7-soldier-tickets.md`

## User stories addressed

- User story 4
- User story 5
