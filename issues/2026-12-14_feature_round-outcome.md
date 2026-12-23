# Round outcome

## Summary

Expose how a round ended and who won, so analyses can tell decided rounds from stopped and cut-off ones at a glance and filter for themselves. Nothing is thrown out by the library.

## Settled

Placement, from `issues/closed/2026-12-14_decision_round-object.md`: a plain function over the message stream, plus `GameState.outcome` with the same answer, None until `RoundEnd` or the end of the stream.

Names: `prd.outcome(demo)` takes a path or a stream of messages, like `tickets.ledger`, and returns an `Outcome`. `EndReason` is `TICKETS`, `TIME_LIMIT`, `STOPPED`, `CUT_OFF` or `UNCLEAR`. All three are in the top `prdemos` namespace.

Shape: `Outcome(reason, winner, certain)`.

- `winner` is 1 or 2, 0 for a draw as in the game, None when nobody won. The team that ran out of tickets is the other one.
- `certain` is False when the answer is computed but could be wrong on some demo even without a bug in our code. What can't be wrong is a fact and stays True, however much work it took to work out.
- Where there is no best guess the reason is unclear. The library does not pick one.

AAS, first match wins. Counts are the 721 AAS rounds of 1,500 random demos:

| What the demo shows | Reason | Winner | Certain | Rounds |
| --- | --- | --- | --- | --- |
| A written 0 | tickets | the other team | yes | 464 |
| The round clock ran out | time limit | more tickets, 0 when equal | no if a team is bleeding, since its last written count is stale | 3 |
| A loss that cost nothing in the last seconds | tickets | the team not bleeding | yes | 111 |
| A loss that still cost tickets in the last seconds | stopped | None | yes | 12 |
| Nobody bleeding | stopped | None | yes | 80 |
| A team bleeding, nothing else to go on | tickets | the team not bleeding | no | 17 |
| Unknown layer, nothing else to go on | unclear | None | - | 6 |
| No `RoundEnd` | cut off | None | - | 28 |

A loss is anything that normally costs tickets: a kill, a down, a costed vehicle. The game says "the battle was indecisive" for a draw; a stopped round is kept apart from that. The computed bleed that would check the 17 is not needed now: `2026-12-23_feature_bleed-speed.md`.

On an unknown layer nobody can say who was bleeding, so when a loss cost nothing the loser is the team with fewer tickets left, by the last written counts, and `certain` is False. Starting tickets don't matter, uneven or not: a round ends at 0. That is 5 of the 111. On the other 106 the bleeding team always had fewer left. AAS only: in vehicle warfare the bleeding team often has more left, so there the winner stays None.

The round clock ran out when `RoundEnd` comes within 15 s after `briefing_time` + `round_length`. It came 4.5-5.0 s after in 55 rounds and 9.3 s in one; four more ran on for 12 minutes to 8 hours, and those did not end by the clock.

Insurgency, always certain because nobody bleeds. Counts are its 429 rounds of the same demos:

| What the demo shows | Reason | Winner | Rounds |
| --- | --- | --- | --- |
| Insurgents at 0, their last cache | tickets | attackers | 156 |
| Attackers at 0 | tickets | insurgents | 115 |
| The round clock ran out | time limit | insurgents, whatever the ticket counts | 39 |
| Any other `RoundEnd` | stopped | None | 106 |
| No `RoundEnd` | cut off | None | 13 |

Other modes get only the checks that need no flag table: a written 0, the time limit, and whether losses in the last seconds still cost tickets. The rest is unclear. Full support: `2026-12-23_feature_other-modes.md`.

The ledger uses the outcome: when the reason is `TICKETS` or `TIME_LIMIT`, the losses of the free seconds before `RoundEnd` are left out of `Ledger.uncharged`. Today it only does so after a written 0. Stopped rounds keep theirs, since losses still cost tickets there, and `entries` doesn't change. The free losses are in neither list: they stay in the demo's `Kill` messages, and a list of their own can come if someone needs it. The free window measured 4.7-5.4 s (`dev/facts.md`, Demo and round); a 2025-02-13 Saaremaa pub that bled out lists 7 false Downs from its last 3 s.

The outcome has no count of kills that cost no ticket. It says how a round ended, not whether its tickets can be trusted: a broken round shows as hundreds of entries in `Ledger.uncharged`.
