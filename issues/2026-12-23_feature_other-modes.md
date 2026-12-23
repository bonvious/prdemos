# Skirmish, vehicle warfare, CNC and gungame

## Summary

Low priority: these modes must not break anything, and an analysis can filter them out by game mode.

The round outcome has full rules for AAS and insurgency only (`2026-12-14_feature_round-outcome.md`). Other modes get the checks that need no flag table: a written 0, the time limit, and whether losses in the last seconds still cost tickets. Whatever those don't settle is unclear. This is what it would take to do better.

In 1,500 random demos: 155 gungame, 121 vehicle warfare, 62 skirmish, 7 CNC.

## Skirmish and vehicle warfare

Both are subclasses of the AAS mode (`gamemodes/skirmish.py`, `gamemodes/vehicles.py`) and change neither its ticket limit, time limit nor bleed. Only the flag table is missing.

Tried on a temporary table: letting `scripts/extract_flag_table.py` also read `gpm_skirmish` and `gpm_vehicles`, a one-line change, adds 101 skirmish and 20 vehicle layers, about 56 KB on top of 264. The flags then match in 47 of 60 skirmish rounds and 114 of 121 vehicle rounds, and `GameState.bleeding_team` works there with no other change.

Left to do:

- Regenerate the table: run the extractor on a game install (the command is in its docstring). It downloads the list of stock maps from the map gallery, and a newer install also brings in whatever changed on the AAS layers.
- Four of these layers use the old bleed system, which `_bleed_delay` in `tickets.py` only looks up for AAS.
- The rounds that don't match: Kokan and Andromeda skirmish are not in the table, Road to Damascus vehicles is but doesn't fit.
- The ledger would start judging bleed by the area rule on these layers. Check its entries before and after.

Vehicle warfare bleeds out silently far more than AAS, because so few tickets are lost any other way: teams go from hundreds of written tickets to 0 with no message. 37 rounds ended with a team bleeding. With each map's bleed speed (`2026-12-23_feature_bleed-speed.md`), 13 reach 0 within 1 s of the real end, 14 reach it 4 to 125 s too early, and 10 don't reach it, three of those with over 700 tickets left. So "the bleeding team ran out", not certain, is mostly right there too.

The team with fewer tickets left, by the last written counts, is not a safe guess for the loser in this mode: in 6 of the 27 that reach 0, the bleeding team had more left. Without the flag table the winner has to stay None.

## CNC

Bleed depends on standing FOBs instead of flags, and its speed on how close the nearest one is to the map's centre (`gamemodes/cnc.py:119`). The demo has every FOB, so it could be worked out, but it is a rule of its own for very few rounds.

## Gungame

Not among the game's python modes read so far, so its rules for tickets and for ending a round are unknown. Of 155 rounds none wrote a 0, 6 ended at the time limit, 146 ended some other way and 3 have no `RoundEnd`.
