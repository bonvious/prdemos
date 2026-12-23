# Spike: delay from placing a FOB to its `FobAdd`

## Question

How long after the request does the tracker write the `FobAdd`? Matching a FOB to the player who stood 5 m behind it only proves anything if we look at the right moment (`2026-12-22_feature_fob-placer.md`).

## Known from the code

1. The request puts a dummy 5 m along the player's yaw (`realityassets.py:639`).
2. The dummy dies. If it moved less than 5 m sideways and at most 1.4 m in height, the real FOB follows (`onDummyAssetDestroyed`, `:341`).
3. 1 s later the FOB is created and the placer's squad is paid (`createAsset`, `:411`).
4. 1 s later the game finds the new object, and the tracker writes the `FobAdd` (`findNewAsset`, `:743`).

So the delay is the dummy's lifetime + 2 s: 5 s if it lives its full `ASSET_DUMMY_TTL` of 3 s. Whether it does is not in the python code.

## To check

- The dummy's lifetime in the game's object files.
- On demos, with FOBs whose paid squad names the placer: how long before the `FobAdd` that squad's leader stood 5 m behind the spot, facing it.
- On the same FOBs, how often the position match picks another player than the paid squad's leader. This is the first real check of the match.

## Output

The delay as a fact in `dev/facts.md`, and the match's error rate.
