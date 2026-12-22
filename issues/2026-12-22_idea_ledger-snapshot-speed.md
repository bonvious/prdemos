# Ledger snapshot speed

Only if the ledger gets too slow.

## Summary

`PlayerSnapshot` holds the position, so a moving player drops `Player`'s cached snapshot nearly every frame, and the ledger snapshots every player every frame (`_record_losses`). On one Alliance AAS round that is 301,954 snapshots and 3.8 s, against 9,047 and 2.6 s with position left out of snapshots.

## Ideas

- The ledger keeps only what it compares (status, teamwork score) per frame and snapshots a player only for a loss, keeping the previous frame's values for losses that need the player as of the frame before (a disconnect clears the squad).
- Positions go on the causes that need them (`Down`, `Death`, cappers) instead of on every snapshot.

Position went into snapshots on purpose: a snapshot without it surprises users.
