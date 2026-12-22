# Backlog

Issues that fit in one line, each starting with its type from `README.md`. Give one a file when it needs more than two sentences.

## Next

In order, files and lines together:

1. `2026-12-12_refactor_tick-naming.md`
2. `2026-12-14_feature_round-outcome.md`
3. `2026-12-16_design_vehicle-loss-weapon.md`
4. Flag capture costs from the flag table, below.
5. `Player.health` docstring, below.

## Lines

- **bug** `Player.health` docstring says 0 is no soldier or an up soldier below 1 HP; 0 is also a down soldier (`dev/facts.md`).
- **feature** Flag capture costs from the flag table: the ledger charges the mode's cost (30 on AAS) for every capture, but the config can set its own per losing team (`enemyTicketLossWhenCaptured`, `ConfigFlag.cost`). In stock AAS only Musa Qala 64 does: flags 503 and 512 cost team 1 nothing and team 2 one ticket.
- **feature** Cut losses within 5.5 s before `RoundEnd` from `Ledger.uncharged`: a round that ends by bleed writes no `Tickets` at 0, so its free seconds are not cut (a 2025-02-13 Saaremaa pub lists 7 Downs from its last 3 s). The free window measured 4.7-5.4 s (`dev/tickets.md`, Round end).
- **feature** Known or unknown layer on the round: an unknown layer shows only as None on `Flag.config`, `Flag.attackers` and `GameState.bleeding_team`, with no reason (custom map, older layout, other mode). A property on `GameState` with the layer match's reason, or a note on the `Ledger`, would let analyses tell which rule judged bleed.
- **feature** `GameState` exposes `clock` but not the phase (staging or round), and the two-phase clock is not yet a fact in `dev/facts.md`.
- **idea** Tag a ticket with the nearest earlier unclaimed `Kill` of that team's victim in its frame, not only the message right before it. Same results on every demo measured (`dev/facts.md`: 1870 of 1887 adjacent, the rest cost nothing), and it survives a message ever written in between; same rule for vehicles (nearest earlier `VehicleDestroyed`) and flags (nearest later `FlagUpdate`).
- **idea** A down written with health 0 reads as dead in `Status`; one ticket in its frame instead of two would tell it apart.
- **idea** Resync past a desync: 4 of 26.7k demos are intact zlib but lose message sync partway, and `read()` stops at the first malformed message; in the 2 measured, valid messages resume after 13 and 133 stray bytes, so scanning forward for a long chain of exactly parsing messages could resume. Rare enough to wait.
- **refactor** Reading and walking a demo runs at about 0.6 s per MB. Profile once it matters.
- **spike** Moments still unexplained in the ticket case notes kept outside this repo: tickets without a status change, changes without a ticket.
- **spike** Check whether a player shot out of a vehicle keeps their seat in their `Down.victim`: the exit may be written in the same `PlayerUpdate` as the death, so the snapshot may already show them on foot.
- **spike** The -1 tickets left `Unexplained` with no candidates (30 in slice 7's 50-round run, `2026-12-13_spike_ledger-hard-cases.md`): how many are health-0 downs and how many are losses of a vehicle nobody entered, which the tracker never writes.
- **spike** Check whether kills and vehicle changes made by admins are handled correctly.
- **spike** `scripts/spikes/status_change_tickets.py` takes each team's baseline from its first `Tickets` message, so it never counts each team's first ticket; use the `ServerDetails` tickets.
- **spike** `scripts/spikes/vehicle_ledger_check.py` should skip drift right before a `VehicleLoss` once bleed is traced (the 4 "unexplained < -1 in a VehicleDestroyed frame" entries on Saaremaa 2025-02-13), and count vehicle tickets smaller than the table cost while the team had enough left: our cost is wrong for that vehicle, since bleed only adds.
