# Spike: true deaths seen before their ticket

Status: in progress. Feeds Q3b of `issues/2026-12-14_grill_ledger-mechanism.md`.

## Known

- From `scripts/spikes/status_change_tickets.py` (PRTA Falcon 2020, U777 Burning Sands 2024, Alliance Yamalia 2026): every costly status change pairs with a -1 ticket in the ticket's own frame, except true deaths (down to dead). Their change comes one frame before the ticket in 9, 42 and 23 cases, two frames before once (PRTA). No change comes after its ticket.
- The pairing is by team and nearness only: a `Tickets` message names no player. So the early pairs are inferred, not proven.

## Game code (decompiled PR Python, read 2026-12-14)

- A soldier costs tickets through two engine events, both handled in `realitygamemode.py`: `PlayerKilled` (going down) and `PlayerDeath` (to the spawn screen). Each calls `addTickets` with the soldier cost, -1 in the public config. An outright death fires both: two -1 messages. A give-up or bleed-out fires `PlayerDeath` only.
- `addTickets` fires `TicketsChanged`, and the tracker writes the `Tickets` message right away. Event dispatch in `realityevents.py` is synchronous. So a ticket lands in the frame of its engine event; nothing in Python delays it.
- The tracker samples players only at its tick (`UPDATE_INTERVAL`, 0.3 s by default, written in the demo header). Events between two ticks land in the next frame, before its `PlayerUpdate`.
- Health is the soldier's damage: -2 when out of 0-100 (down), 0 when the player has no soldier. A true death shows as health leaving -2.
- `Kill` messages are written only when both victim and attacker exist; the ticket is taken either way.
- No ticket is taken once the round has ended (`g_end`), or if the config has no soldier cost.
- Forced kills (`rcore.killPlayer`: admin, kit rules, civilian rules) set damage to 0 and kill one second later.

So the user's invariant holds in code: every down and every true death costs exactly one ticket, written in the frame of its engine event, except after round end.

## Hypothesis

The engine changes the soldier (removes it, or puts its damage back in range) before it fires `PlayerDeath`. When a tracker tick falls in that gap, the tracker sees the death one frame before the ticket. A gap longer than one tick (server hitch) gives two frames.

## Need to know

- Is the pairing right: per early pair, the other candidates in the window, and a shift control (ticket stream moved by k frames).
- The bound: largest lead over many demos, and whether it depends on version, server or tick interval.
- The cause: victim's raw `(is_alive, health)` from two frames before to one after; health at the lead frame (0: soldier gone; 0-100: damage reset); frames since down (bleed-out runs on a timer, give-ups spread); `Kill` or not.
- Overlap risk: how often a waiting true death and another unpaired change of its team share the window.
- The unpaired downs (26, 4, 9): by the invariant each should have a ticket, so either the status read is wrong there or the event is missing.

## Sample

The dump (`_Demos/Dumps`, 26,626 demos, 2023-2026, 8 servers) stratified by server and year, about 4 per server-year, plus about 10 older demos from the bank.

## Results: 54 AAS event demos (2026-12-15)

`scripts/spikes/status_change_tickets.py`, status from `PlayerState.status`, over every `gpm_cq` demo in the bank's events folder, 2023-09 to 2026-11. 247 MB in 151 s.

- Never seen: a ticket in an earlier frame than its status change.
- Down to dead: ticket in the same frame 13,670 times, 1 frame late 1,368 (9%), 2 frames late 7.
- Down: same frame 24,896, 1 frame late 20 (new: downs can be late too).
- Insta death: first ticket same frame 4,987; second ticket same frame 4,887, late by 1, 7 and 17 frames once each (the 7 and 17 are likely wrong pairs from the greedy pairing).
- Leave while up or down: same frame 659.
- Unpaired: 70 tickets (36 of them in one one-life event), 438 downs, 126 down to dead, 47 insta deaths, 144 insta death second tickets, 22 leaves.
- Moments picked for checking by eye are kept outside this repo, since they name players.
- One-life events ban a player for dying. In Thunder 2025-11-22, 119 of 214 single tickets fall in a frame with a disconnect. Dying and leaving in one frame shows as one change (up to disconnected) for two tickets, so 36 tickets stay without a change. Per-frame status comparison loses statuses passed through inside a frame.
- 2026-12-06 Burning Sands (added later, 1204 single tickets): down to dead 1 frame late 24 times, 1 ticket without change.
