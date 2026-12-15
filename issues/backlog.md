# Backlog

One-liners too small for their own issue. Promote one to a file when work starts.

- One-life events: a player who dies and is banned in one frame shows as one change (up to disconnected) for two tickets. Not supported; left out of samples.
- Tickets overridden on the server (header says 650, play starts at 800 or 850): the first `Tickets` message jumps up. Not supported.
- Moments still unexplained in the ticket case notes kept outside this repo: tickets without a status change, changes without a ticket.
- `scripts/spikes/status_change_tickets.py` takes each team's baseline from its first `Tickets` message, so it never counts each team's first ticket. Use the `ServerDetails` tickets.
- `tickets.py` comment "health 0: no soldier" is wrong: 0 is also an up soldier below 1 HP or a down soldier.
- Reading and walking a demo runs at about 0.6 s per MB. Profile once it matters.
- A down written with health 0 reads as dead in `Status`; one ticket in its frame instead of two would tell it apart.
- Idea: tag a ticket with the nearest earlier unclaimed `Kill` of that team's victim in its frame, not only the message right before it. Same results on every demo measured (`docs/internals/facts.md`: 1870 of 1887 adjacent, the rest cost nothing), and it survives a message ever written in between. Same rule for vehicles (nearest earlier `VehicleDestroyed`) and flags (nearest later `FlagUpdate`).
- Proposal: a round that ends by bleed writes no `Tickets` at 0, so the free seconds before its `RoundEnd` are not cut from `Ledger.uncharged` (a 2025-02-13 Saaremaa pub lists 7 Downs from its last 3 s). Cut losses within 5.5 s before `RoundEnd`: the free window measured 4.7-5.4 s (`docs/tickets.md`, Round end).
- Bugged Talbisah (`tracker_2026_04_22_talbisah_gpm_cq_32`): team 1 started at 4 tickets and about 330 downs cost nothing. Not supported. If needed for compatibility, detect it by server version and map name; the exact version is not recorded yet.
- Check whether a player shot out of a vehicle keeps their seat in their `Down.victim`: the exit may be written in the same `PlayerUpdate` as the death, so the snapshot may already show them on foot.
- The 4 "unexplained < -1 in a VehicleDestroyed frame" entries on Saaremaa 2025-02-13 are drift split off vehicle tickets; `scripts/spikes/vehicle_ledger_check.py` should skip drift that sits right before a `VehicleLoss` once bleed is traced.
- Investigate the vanished truck on Burning Sands 2024-12-22 (`ger_trk_support`, id 31, team 2, frame 3955, about 21 min in): full health, no killer, `VehicleDestroyed` written after the frame's `PlayerUpdate`, no ticket. Why did the engine drop it: an abandoned-vehicle despawn, a map script, something else? Check who drove it last and where it stood, and how often vanished vehicles show up across more demos. The ledger skips it as `Vehicle.vanished`; this would turn that from a code reading into an observed rule.
- Post-MVP: the capturing team's soldiers inside the flag's radius at the moment of capture, on `FlagLoss`. The game knows them (`getPlayersInAreaofTeam`), the tracker does not write them, so they would come from player positions, which `GameState` does not keep yet.
- `scripts/spikes/vehicle_ledger_check.py` should count vehicle tickets smaller than the table cost while the team had enough left: our cost is wrong for that vehicle (bleed only adds). `_emit_charged` gives such a ticket whole to the loss for it.
