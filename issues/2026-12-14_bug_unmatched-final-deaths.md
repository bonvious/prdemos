# Lone -1 tickets left Unexplained next to a final death

## Summary

A lone `Tickets` -1 (no `Kill` right before it) is a final death candidate. The matcher pairs it with a downed player of that team whose health went from -2 to 0 within one frame of the ticket. Some stay `Unexplained` although such a health change exists in the same frame. **[tested: `scripts/spikes/unmatched_soldiers.py` on the PRTA Operation Falcon 2020, Alliance Yamalia 2026 and U777 Burning Sands 2024 demos: 9, 2 and 6 cases at offset 0]** Expected: a `Death`.

## Suspects

- The player has no open `Down`: their down's ticket was not right after a `Kill` of that team (teamkill, team at 0 tickets, artillery), or an earlier ambiguous death consumed it. **[unknown]**

## Also from the same spike

- Healthy to 0 with no `Kill` near the ticket: 4, 2 and 15 cases. Soldier deaths the tracker wrote no event for, like a crash killing everyone inside. Expected to stay `Unexplained` until a cause is found.
- Nothing near: 22, 10 and 23 cases. Unknown.
- The spike's offset table (health change frame minus ticket frame for matched deaths) is flawed: it takes the nearest change of any wounded player, not the victim's own. Redo it per victim before concluding whether a health change can come before its ticket.

## Idea

Matching tickets to health changes greedily within a fixed window can turn a certain match ambiguous when the window widens. A global assignment over the whole round (each ticket to one health change, nearest first, ambiguous only when truly symmetric) would not. Consider if widening is ever needed.

## Findings (2026-12-14)

The "wounded -> 0 at +0" counts above came from a spike that did not filter by team or skip deaths already matched. Redone with `scripts/spikes/same_frame_deaths.py` on the same three demos. **[tested]**

- Real same-frame skips: 5, 0 and 2 (not 9, 2 and 6). The rest were other-team players, already matched deaths, or players never downed.
- Cause of nearly all of them: the player was downed with no `Kill` message, so no `Down` entry exists and the matcher never knew they were wounded. Their later true death then has no downed candidate.
- Why there is no `Kill`: the tracker skips it when the game knows no attacker (`realitytracker.py:664`), but the game mode still takes the soldier ticket (`realitygamemode.py:204`). Seen on vehicle passengers when the vehicle is destroyed.
- Such downs also explain lone -1s directly: 15, 4 and 22 lone -1s per demo have a same-team health change from alive to wounded or 0 within one frame, not claimed by any `Down`.
- Left after that: 15, 10 and 18 lone -1s with nothing near within one frame.

Proposed fix: a lone -1 is either a true death (wounded -> 0 of a downed player) or a down with no `Kill` (alive -> wounded or 0 of a team player not claimed by a `Down`), matched by health within one frame. The second becomes a `Down` with `attacker=None`, and the player joins the downed set so their true death matches later.

## After the fix (2026-12-14)

Downs without a `Kill` matched as `Down(attacker=None)` (slice `2b-downs-without-kill.md`). `scripts/spikes/same_frame_deaths.py` on the same three demos, sum check passing on all: **[tested]**

| Demo | Down | Death | Unexplained | Bleed | Unexplained -1 |
|---|---|---|---|---|---|
| PRTA Falcon 2020 | 412 | 305 | 57 | 43 | 26 |
| Alliance Yamalia 2026 | 985 | 631 | 43 | 2 | 14 |
| U777 Burning Sands 2024 | 506 | 357 | 88 | 9 | 30 |

- "A down with no Kill message" is gone on all three.
- "Unexplained skip" left: 2 on PRTA, to look at.
- "No wounded -> 0, no down with no Kill" (nothing near) is 20, 10 and 26, up from 15, 10 and 18. Likely a spike label shift: when two lone -1s within a frame compete for one down, the loser falls into this row. Not a matcher concern: lone -1s of a team within a frame are interchangeable, an entry only takes its message's frame and `remaining`. Total unexplained -1s fell.

## Kill victims without a drop (2026-12-14)

`scripts/spikes/kill_without_drop.py`: of 1870 ticketed kills on the three demos, 4 have no victim drop within one frame. Two (U777) have the drop two frames before the ticket, so the ±1 window misses real n-2 offsets. Two (PRTA 3:34:28, U777 3:33:21 game clock) have the victim at health 0 with no drop within 10 frames: killed while already showing no soldier, cause unknown. Without a drop the matcher makes a revivable `Down`, which may be wrong for these. Worth watching in the demo before widening the window.

Update: all four are the same kind. The victim went from alive straight to 0 (no wound) 2, 2, 11 and 16 frames before the `Kill`, the drop was paid by no other ticket, and the `Kill` and its ticket came late. So the -2 drops are the same death as their `Kill`, and the lead has no fixed limit: 16 frames is the largest seen. The ledger makes these revivable `Down`s, which is wrong: they died outright. Matching a `Kill` to the victim's last unclaimed alive-to-0 drop, however far back, would fix it.

## Leavers (2026-12-14)

Alive leavers cost a ticket the ledger leaves `Unexplained`: 15, 11, 15 of the unexplained -1s sit next to one. Split off as `issues/closed/2026-12-13_ticket-ledger/closed/2d-leavers.md`.

Update 2 (correction): the `Kill` is not late, the drop is not real. Health is written truncated to an integer (`realitytracker.py:486`), so a soldier left below 1 HP shows as 0 while alive. In all four cases the 0 is rewritten every 3-4 frames (the hidden value keeps falling) and the vehicle exit comes at the `Kill` frame. The death happens at the `Kill`, and the n-2/n-11/n-16 offsets are bleed time, not latency. Fix direction: a 0 is not a death on its own; the `Kill` is the down, and an alive-to-0 drop is a death only when no later 0 rewrite shows the soldier still alive.
