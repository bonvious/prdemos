# Bleed speed

Not needed now: which team bleeds, `GameState.bleeding_team`, is good enough for the round outcome. This would tell how fast.

## Summary

The game's bleed can be computed instead of only noticed: tickets per second = the map's loss per minute / 60 x the flags' area difference / 100 x the multiplier (`updateTicketLoss`, `realityflags.py:132`). The multiplier and the area rule are in `dev/facts.md`; the map's loss per minute is the missing part. Counting down from the bleeding team's last written count then gives its tickets at any moment.

It would tell a bleed-out from a round stopped while a team was bleeding, find bleed-outs that wrote no `Tickets` message at all, and size the bleed the ledger now misses when it stops before the team's next ticket.

## What it takes

- `scripts/extract_flag_table.py` also reads `gameLogic.setTicketLossPerMin <team> <tickets>` and `setTicketLossAtEndPerMin` from each map's `init.con`. Speed is per team: Assault on Mestia, Ramiel and Sbeneh Outskirts give the two teams different ones. The Falklands' skirmish layers set their own in `init_skirmish16.con` and `init_skirmish32.con`.
- The old bleed system, per layer, moves into the table from the hand-written `_OLD_BLEED_LAYERS` in `tickets.py`: its layers place `dummy_useOldBleedSystem`. Old bleed has no multiplier and no 10-minute delay.
- A constant for how close to 0 counts as bled out.

## Measured

On 1,500 random demos (721 AAS rounds), with today's configs:

- 106 rounds on known layers wrote no 0 but had free losses in their last seconds, so a team bled out. Computed bleed reaches 0 within 1 s of the real moment in 72, and has 3 tickets or fewer left in 21 more. In 9 the game was 1.4 to 21.6 s later than computed, and in 4 it was faster, with 6 to 18 tickets left. Only 4 of the 106 are on old bleed layers.
- 17 more rounds ended with a team bleeding and nothing in the last seconds to prove how. Computed: 12 bled out, 5 did not, with 47 to 600 tickets left.

## Known problems

- Grostok and Battle of Ia Drang demos bleed several times faster than today's configs give, so 3 of those 5 are doubtful. The speed probably changed between game versions: `2026-12-13_spike_game-version-bleed.md`.
- A flag being recapped pauses bleed and the demo does not show it. It may explain the 9 late rounds, not checked.
