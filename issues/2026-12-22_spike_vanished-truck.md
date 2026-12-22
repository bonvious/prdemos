# Spike: the vanished truck

## Question

On Burning Sands 2024-12-22, `ger_trk_support` (id 31, team 2) vanishes at frame 3955, about 21 min in: full health, no killer, `VehicleDestroyed` written after the frame's `PlayerUpdate`, no ticket. Why did the engine drop it: an abandoned-vehicle despawn, a map script, something else?

## To check

- Who drove it last and where it stood.
- How often vanished vehicles show up across more demos.

## Output

The ledger skips it as `Vehicle.vanished`; this would turn that from a code reading into an observed rule.
