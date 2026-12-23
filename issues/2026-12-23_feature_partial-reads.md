# Partial reads

Read only the parts of a demo an analysis needs, so scans over thousands of demos run many times faster. Ideas and measurements only: nothing here is decided.

## Why

Nearly all the time goes into decoding messages, and close to 90% of that into `PlayerUpdate`. `GameState`'s own work is 0.4-0.5 s of a demo's 2-3 s, so switching off what it computes saves little. Not decoding a message saves a lot, because every message starts with its length and can be stepped over.

`GameState` over three AAS demos of about 8 MB, best of two runs:

| Decoded | Seconds |
| --- | --- |
| Everything | 2.0-2.1 |
| All but `PlayerUpdate` | 0.19-0.25 |
| All but `PlayerUpdate` and `VehicleUpdate` | 0.10-0.13 |
| Vehicles only | 0.13-0.17 |
| Flags and tickets only | 0.04-0.05 |

## Ways to say what to read

- By message type, on `read()`: types to skip, or the only types to keep. The first starts from everything and takes away, the second starts from nothing and adds. Small, and it needs no change in `GameState`, which takes any stream of messages.
- By feature, on `GameState`: players, vehicles, flags, FOBs, and so on, each knowing the message types it needs. Reads better and can't be combined wrongly, but it is a second vocabulary to maintain on top of the message types.
- Named presets on top of either, such as flags and tickets only.
- What the default is: everything, with costly parts to opt out of; nothing, with parts to opt in to; or some middle set to override both ways.
- By field, inside `PlayerUpdate`: positions alone are about 40% of its decoding time, so health, score and seats without positions may be a useful middle. A field that isn't decoded can still be stepped over.
- Lazily: keep a message's bytes and decode a field when first read. Nothing to configure, but every message object gets more complex and slower to read in full.

## What goes wrong when messages are missing

Tried on one AAS demo, leaving out one type at a time:

- It raises: without `FlagList`, `FobAdd`, `PlayerRemove`, `RallyRemove` or `VehicleAdd`, because a later message refers to something never added or not yet gone.
- It gives an empty answer: without `PlayerUpdate` there are no positions, health, scores or squads, and vehicles have nobody in them.
- It gives a wrong answer: without `PlayerUpdate` a vehicle that vanished reads as destroyed, since `GameState` tells the two apart by whether the frame's `PlayerUpdate` came first.

So the user has to be able to tell "not read" from "none". Options: raise when a part that wasn't read is asked for, return None, or only say so in the docstrings. A type that others depend on could be read anyway, or refused.

## Also to think about

- The ledger needs `PlayerUpdate`, so it gains nothing. It should refuse a partial stream rather than return a wrong ledger.
- The round outcome needs `PlayerUpdate` only for downs without a `Kill`. Check how many rounds change without it: an outcome for a whole collection is the most likely fast scan.
- `read()` finds damage by checking that a known type's body is read exactly. Skipped types go unchecked, so a desync would show later or not at all.
- `limit` counts yielded messages, so skipping changes where it stops.
- Costly extras that are computed rather than read, such as a FOB's placer, could use the same switch: `2026-12-22_feature_fob-placer.md`.
- Making the `PlayerUpdate` decoder itself faster helps everyone without a switch, and could make the field idea unnecessary.
