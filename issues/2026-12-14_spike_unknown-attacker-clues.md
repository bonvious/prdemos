# Spike: clues to the attacker of a down without a Kill

## Question

A down without a `Kill` has `attacker=None`: the game knew no attacker, so the tracker wrote nothing. Can the demo still point to who caused it, as a separate, labelled inference rather than a fact in the ledger?

## Example

PRTA Operation Falcon 2020, game clock 4:56:30 (frame 1582): Dubai destroys vehicle 10. Hunter11 gets a `Kill` by Dubai; Unicode, who had just got out, goes wounded in the same frame with no `Kill`. Watched in the demo: Unicode was splashed, possibly by the wreck's secondary explosion.

## Clues to test

- `VehicleDestroyed.killer` in the same frame, for players who were in or next to that vehicle.
- Seat history: the player was in the destroyed vehicle in the previous frame.
- Distance from the destroyed vehicle's last position.
- Projectile messages (`ProjectileAdd`/`Remove`) near the player in that frame.

## Context

- Player knowledge: a primary explosion usually credits the kill; a missing `Kill` suggests a secondary explosion or another source with no attacker (fall, crash).

## Not blocking

The ledger keeps `attacker=None`. Any attribution from this spike belongs in an analysis or a separately named field, never in `Down.attacker`.
