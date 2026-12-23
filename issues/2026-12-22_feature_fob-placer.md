# FOB placer

## Summary

The game knows who placed a FOB but the tracker does not write it. Matching the game's own rules (`realityassets.py`: commander or squad leader, officer or civilian kit, up, on foot, same team, FOB 5 m along their yaw) finds exactly one candidate for 99.4% of 846 FOBs in 50 rounds, several for 0.5% and none for one.

## Next

- Start from the score: the game pays the placer's squad 75 teamwork score 1 s before the `FobAdd` (a commander gets it alone, as command score), at most once per player in 300 s. In 100 AAS demos, 1,549 of 1,891 FOBs have exactly one squad paid, 17 have several and 325 none. The placer is whoever led that squad when the FOB was requested, up to 5 s before the `FobAdd`, not when it was paid: in 60 demos the leader changed or was gone in 4 of 1,001. The limit explains the unpaid ones: 194 of 197 had their nearest leader's squad paid within the 300 s before.
- Use the position match only for the FOBs nobody was paid for, once its delay is known: `2026-12-23_spike_fob-placement-delay.md`.
- Look into the FOB with no candidate.

Could end as a placer on `Fob`.
