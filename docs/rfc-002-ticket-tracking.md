# RFC-002: Ticket Tracking

## PR ticket mechanics

A team's ticket count decreases on player casualties:

| Event | Ticket cost | Total |
|-------|------------|-------|
| Down (KILL message) | -1 | -1 |
| Full death (give-up, bleed-out, disconnect, insta-death) | -1 | -2 |
| Revive | 0 (no ticket returned) | -1 |

"Down" = incapacitated, has a window to be revived. "Dead-dead" = fully dead, must respawn.

## Paths to full death (-2 tickets)

1. **Give-up**: Player voluntarily respawns while downed. No explicit message; detected as is_alive=True without REVIVE in same tick.
2. **Bleed-out**: Player not revived within 5 minutes. Same detection as give-up (is_alive=True, no REVIVE).
3. **Disconnect while downed**: PLAYER_REMOVE while in pending-down state. Cannot be revived, instant dead-dead.
4. **Insta-death**: No down state, straight to dead-dead. -2 tickets from one event.

## Insta-death causes

- **Vehicle destruction**: Player inside a destroyed vehicle. Detectable if we track vehicle occupancy.
- **Massive damage**: Certain weapons/explosions at close range. Hard to detect reliably.
- **Finished while downed**: Explosive hits a downed player. Would appear as a second KILL on same victim while in pending-down state.

## Detection from messages

### Revive (1 ticket)
- KILL on victim (down, -1 ticket)
- Later: REVIVE with patient=victim + is_alive=True in same tick
- Empirically confirmed: REVIVE always appears before is_alive=True in the same tick (20/20 samples)

### Give-up / bleed-out (2 tickets)
- KILL on victim (down, -1 ticket)
- Later: is_alive=True on victim WITHOUT REVIVE in same tick (-1 more ticket)

### Disconnect while downed (2 tickets)
- KILL on victim (down, -1 ticket)
- Later: PLAYER_REMOVE on victim while still in pending-down state (-1 more ticket)

### Insta-death (2 tickets)
- Deferred. For now, all KILLs are treated as downs.
- Future: detect vehicle deaths via vehicle occupancy tracking.
- Future: detect double-KILL on same victim (finished while downed).

## 5-minute bleed-out timer

Need to track elapsed time since down: `(current_tick - down_tick) * 0.3` seconds.

Relevant for: players still downed at ROUNDEND. If downed >5 min before round end, they bled out (2 tickets). If <5 min, ambiguous -- could go either way. Simplest approach: treat as 1 ticket (down only) if round ends before timer expires.

## Implementation plan

### Phase 1 (simple)
- Track `is_alive` in PLAYER_UPDATE handler
- Track pending downs: `player_id -> down_tick` on KILL
- Resolve on REVIVE: remove from pending, count 1 ticket
- Resolve on is_alive=True without REVIVE: remove from pending, count 2 tickets
- Resolve on PLAYER_REMOVE while pending: count 2 tickets
- Ignore insta-death distinction (all KILLs = downs)

### Phase 2 (later)
- Vehicle occupancy tracking for insta-death detection
- Double-KILL detection (finished while downed)
- Massive damage heuristics
- 5-minute timer for ROUNDEND edge case
