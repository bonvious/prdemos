# Round clock

In-game time has two phases. Staging counts down from a few minutes to 0, then players spawn and the round timer counts down from a few hours to 0. The exact lengths are server settings.

prdemos only gives `time` as seconds since the first message of the demo (`GameState.time`, ticket ledger entries). That includes staging, so it matches neither the staging countdown nor the round timer that players saw. An AAR wants "flag lost at 3:12:40" on the in-game clock.

## To do

- Find where the tracker gets the staging and round lengths and the moment staging ends: the tracker viewer's JS and `realitytracker.py`.
- Record the two-phase clock as a game fact in `docs/`.
- Expose the phase and the in-game clock from `GameState`, so the ledger and other analyses can show both.
