# Ledger as a frame stream

`GameState` lets a user read what it tracks and still get the raw messages of each frame for everything it does not, and use both side by side. The ticket ledger does not: `ledger(demo)` returns only the final `Ledger`, with no access to the game state or messages behind it. Where the ledger is incomplete, the user is left on their own.

## Proposal

Two doors over one engine:

- `tickets.ledger(demo)` stays the one-call door for the final `Ledger`, and becomes a collect over the stream.
- A frame stream, mirroring `GameState.advance()`: per frame the messages, the `GameState` and the entries of that frame.

Entries need no lag: a ticket's loss is never in a later frame than the ticket (`docs/internals/facts.md`), so every entry is final at the end of its ticket's frame. Only `uncharged` waits for the round's end: the planned cut of a bleed-ended round (the last 5.5 s before `RoundEnd`) can only be made once `RoundEnd` arrives. So uncharged losses are read from the tracer after the loop, the way `GameState` holds its state outside the iteration.

## Cost

About 30-40 lines and 3-4 tests: `trace()`'s loop becomes a generator yielding each frame's new entries, `ledger()` collects it. The cost is in the API:

- The tracer goes public, with a documented life cycle: one use, `uncharged` valid only after the loop. This reverses the decision that `ledger()` is the only door (`issues/2026-12-15_grill_ledger-implementation.md`).
- Two ways to use the ledger, which docs and tests keep equal.
- The tracer owns and drives its `GameState`; users read it but must not advance it.

## Alternatives

- Observer: the user drives `state.advance()` and feeds each frame to a `Tracer.step(state, messages)` returning new entries.
- Provenance: each `Entry` keeps the raw messages it came from (its `Tickets`, `Kill`, `PlayerUpdate` record).
- Richer snapshots: entries capture more frozen state at the event (squad, vehicle), as `PlayerSnapshot` does for players.
- Frame as join key: keep the ledger eager, document `frame` as the key, and let users walk `GameState` a second time and join.

## When

Not needed for slices 8-11, and adding it later does not change the entries.
