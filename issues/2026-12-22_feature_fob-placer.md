# FOB placer

## Summary

The game knows who placed a FOB but the tracker does not write it. Matching the game's own rules (`realityassets.py`: commander or squad leader, officer or civilian kit, up, on foot, same team, FOB 5 m along their yaw) finds exactly one candidate for 99.4% of 846 FOBs in 50 rounds, several for 0.5% and none for one.

## Next

- Confirm the placement dummy's lifetime (`ASSET_DUMMY_TTL` = 3 s?) in the game's object files to pin the delay from request to `FobAdd`: about 5 s if the dummy lives its full TTL; the data gives only a lower bound, median 2.8 s.
- Narrow the search window to that delay.
- Look into the FOB with no candidate.

Could end as a placer on `Fob`.
