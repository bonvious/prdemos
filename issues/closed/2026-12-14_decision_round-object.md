# Decision: a round object next to the game state

## Question

Where do facts about the whole round live: server details (map, layer, `briefing_time`, `round_length`, start tickets), the outcome (decisive, timeout, stopped, cut off), the round clock? Today `GameState` mixes the current state of things (players, tickets, the frame and time) with whole-round facts it happens to see.

## Options

- Everything on `GameState`: one object; but whole-round facts like the outcome are only known at the end, while the state means "now".
- A `Round` object built from a demo, holding the whole-round facts, with the per-frame state beside it; `GameState` could then be named `State`.
- Round facts as plain values returned by functions (`outcome(demo)`), no object.

## Decision (2026-12-22)

No `Round` object for now; `GameState` stays the one object and keeps its name.

- Start facts: `GameState.details`, the `ServerDetails` message itself, None before it. The ledger reads it instead of parsing `ServerDetails` again.
- Outcome: a plain function over the message stream, so rounds can be filtered without walking `GameState`; `GameState.outcome` calls the same function and is None until `RoundEnd` or the end of the stream.
- Accumulations (`round_fobs`, `everyone`, ...) and the round clock stay on `GameState`.
- A `Round` may come later as the layer above that controls and re-runs game states; nothing needs it yet.

## Related

The ledger's player shape (slice 2c) settled on an entity holding a frozen value: the live `Player` holds a `PlayerState` rebuilt on every change. The round question has the same shape: something that lasts the whole round, and what is true at one frame. A frozen state for the whole round per frame would cost far more than a player's (every player, vehicle and flag), so the parallel may hold for naming and roles rather than for freezing.

## Blocks

Nothing in the ticket ledger. Needed before `2026-12-14_feature_round-outcome.md` and `2026-12-13_feature_round-clock.md` pick where their results live.
