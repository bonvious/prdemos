# Decision: a round object next to the game state

## Question

Where do facts about the whole round live: server details (map, layer, `briefing_time`, `round_length`, start tickets), the outcome (decisive, timeout, stopped, cut off), the round clock? Today `GameState` mixes the current state of things (players, tickets, the frame and time) with whole-round facts it happens to see.

## Options

- Everything on `GameState`: one object; but whole-round facts like the outcome are only known at the end, while the state means "now".
- A `Round` object built from a demo, holding the whole-round facts, with the per-frame state beside it; `GameState` could then be named `State`.
- Round facts as plain values returned by functions (`outcome(demo)`), no object.

## Leaning

None yet. The `Round` option reads best: "the state" is what is true at this frame, "the round" is what is true of the whole demo.

## Blocks

Nothing in the ticket ledger. Needed before `2026-12-14_feature_round-outcome.md` and `2026-12-13_feature_round-clock.md` pick where their results live.
