# Ticket cases

When the ledger can pair a ticket with the status change that caused it. For the grill in `issues/closed/2026-12-14_grill_ledger-mechanism.md`.

## Timing

| Case | Tickets | Ticket vs status change |
| --- | --- | --- |
| Down | 1 | same frame |
| Insta death (up to dead) | 2 | same frame |
| Down to dead (finish, give-up, bleed-out) | 1 | same frame, or 1-2 frames later |
| Leave while up or down | 1 | same frame |
| Vehicle, flag, bleed | varies | not measured yet |

Never seen: a ticket in an earlier frame than its status change.

Counts for "later" (PRTA Falcon 2020, Alliance Yamalia 2026, U777 Burning Sands 2024): 1 frame later 9, 42, 23 times; 2 frames later once (PRTA). From `scripts/spikes/status_change_tickets.py`.

## Example: down to dead, ticket one frame later

```
frame f-1:  PlayerUpdate  A: down -> dead
            Tick
frame f:    Tickets       A's team -1
            PlayerUpdate
            Tick
```

## Other facts

- Inside a frame, a `Kill` comes right before the `Tickets` it caused, and `PlayerUpdate` comes after both. The ledger reads whole frames, so this order inside a frame never matters to it.
- A down without an attacker (fall, unknown) costs a ticket but writes no `Kill`.
- A revive gives nothing back.
- No tickets are taken once the round is over.

## Open

- 26, 4, 9 downs with no ticket. By the game code every down costs one.
- 1, 0, 1 tickets with no status change.
- Why down to dead is sometimes late: `issues/closed/2026-12-14_spike_true-death-lead.md`.
- Custom event rules (one-life events) may change costs.
