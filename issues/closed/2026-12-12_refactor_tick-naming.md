# Tick naming

Won't fix (2026-12-22): message classes mirror the protocol's names and the values as the writer writes them, so `Ticks`, `Ticks.ticks` and `ServerDetails.demo_time_per_tick` keep their names and units; conversions to frames and seconds live in `GameState`. Only the `Ticks` docstring wording changed.

## Summary

"Tick" means two different things in prdemos:

1. **Time unit, 0.04 s.** `Ticks.ticks` is "game time since the previous Ticks, in 0.04 s units" (`_messages.py:428`). The writer computes it as wall time divided by 0.04 (`realitytracker.py:128`).
2. **Snapshot, about 0.3 s.** The `Ticks` docstring (`_messages.py:425`) and the README say every message before the next `Ticks` "belongs to the current tick". The writer emits one `Ticks` per update-timer run (`g_update_interval`, default 0.3 s), after sending the state diffs.

One snapshot is usually 7 to 9 time-unit ticks, so "8 ticks later" and "1 tick later" can describe the same lag. This caused a misreading during the ticket-ledger design, where a lag of one snapshot was first reported as "+8".

`ServerDetails.demo_time_per_tick` adds to it: it is the snapshot interval, not the time unit (`protocol-discrepancies.md`, "Time Per Tick").

## Proposal

Give each meaning its own word, and use it everywhere (code, docstrings, README, docs):

- **Frame**: one snapshot, the group of messages after one `Ticks`. Counted by the number of `Ticks` messages.
- **Time**: seconds. The 0.04 s unit stays an internal detail of the writer, not a public term.

Candidate renames, to settle when doing this:

- `Ticks` message class: `Frame`, or keep the protocol name `Ticks` and only document the meaning.
- `Ticks.ticks`: `elapsed` (in 0.04 s units), or expose seconds directly.
- `ServerDetails.demo_time_per_tick`: `frame_interval`.

No backward compatibility needed (pre-1.0).

## Scope

- `src/prdemos/_messages.py`, `_parser.py`, `__init__.py`
- `README.md` (time section, message table)
- `dev/notes.md`, `docs/protocol-discrepancies.md`, `dev/tickets.md` wording
- Tests that reference `Ticks.ticks`

## Related

The ticket ledger (`tickets.py`, planned) uses `frame` and `time` in its entries and does not depend on this rename.
