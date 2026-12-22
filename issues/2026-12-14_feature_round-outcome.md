# Round outcome

## Summary

Expose how a round ended as a fact, so analyses can tell decisive rounds from timeouts, stopped and cut-off rounds at a glance and filter for themselves. Nothing is thrown out by the library.

## Outcomes

- Decisive: a team's tickets reached 0.
- Timeout: `RoundEnd` at `briefing_time` + `round_length` (both in `ServerDetails`). Needs a tolerance: demo time is a sum of `Ticks` every 0.3 s and `RoundEnd` is written on the game status change, not on a tick. Measure the real gap on demos before choosing it.
- Stopped: `RoundEnd` earlier with both teams above 0 (`!runnext`, admin). Not yet confirmed on a demo known to be runnext.
- Cut off: no `RoundEnd`. The ticket ledger raises on it; a partial round's totals mislead.

Sample of 40 archive demos: 34 decisive, 5 with `RoundEnd` and both teams above 0, 1 truncated.

## Open questions

- Where it lives: on `GameState` (`state.details`, `state.outcome`, set when the `RoundEnd` step is yielded, `None` before), or a `Round` object holding the fixed facts and owning the `GameState`. A `Round` would also be the natural home for "how did this demo end" without writing a loop.
- The ledger stops at a team's 0 tickets but not at the clock reaching the round length (`issues/closed/2026-12-15_grill_ledger-implementation.md`, branch 4 decided both); `tickets.py` never reads `round_length`. A timeout outcome needs the same check.
- Kills without a ticket (a bugged map had team 1 start at 4 tickets and 330 downs charge nothing): expose a count next to the outcome so analyses can spot broken rounds?
