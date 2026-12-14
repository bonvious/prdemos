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
