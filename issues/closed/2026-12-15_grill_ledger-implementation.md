# Grill: ledger implementation, modules and classes

Status: in progress (2026-12-15). Turns the mechanism in `issues/2026-12-13_ticket-ledger/design.md` into code structure; replaces the capture/match code in `tickets.py` (`_Capture`, `_KillFact`, `_StatusDrop`, `_TicketsReading`, `_match`, `WOUNDED`).

## Triage

Order of the grill, each depending on the one before:

1. Shape of the pass: how the one pass over `GameState.advance()` is laid out in code, and who holds the memory carried between frames
2. Module layout: one `tickets.py` or a package, and where the bleed flag table and its extraction script live
3. Flags in `GameState`: whether flag ownership and the bleed flags are core state or `tickets` memory
4. Entries: where `candidates` lives, the leaver's entry, `weapon` on `Down`
5. Bleed flag table: format, key, how a demo's layer is matched
6. Tests: which behaviours get synthetic frame tests, and whether a real demo becomes a golden test

## Answers

(filled in as each branch settles)

### 1. Shape of the pass (decided 2026-12-15)

- Decided (2026-12-15): one private class holds the memory carried between frames and turns each frame into entries; tested through `ledger()` on synthetic frames.
  - Alternatives considered: one function with local state (one long loop); a tracker per cause plus a pairer (four thin classes around one decision); chained generators (pairing needs tickets and changes at once, so stages leak).
- Decided (2026-12-15): the class is `_TicketTracer`: it traces each ticket back to its event. Named for what it does, not for how it runs ("pass").
  - Alternatives considered: `_Reconciler`, `_Bookkeeper`, `_Auditor`, `_CauseFinder`, `_TicketExplainer`, `_TicketMatcher`, `_LedgerWriter`. `_Attributor` ruled out: attribution is analysis.
- Decided (2026-12-15): `Ledger` stays the frozen result, built by `_TicketTracer` at the end of the round. The working memory is meaningless after the round, and a consumer sees only facts.
  - Alternatives considered: `Ledger` builds itself (stays mutable, carries dead fields); `ledger()` returns only entries (round metadata, such as whether bleed flags are known for the layer, has nowhere to go).

### 2. Module layout (decided 2026-12-15)

- Decided (2026-12-15): one `tickets.py` holds the entries, `Ledger`, `_TicketTracer` and `ledger()`; the capture/match code is deleted. The bleed flag table ships as package data; the script that extracts it from the game install lives in `scripts/`, since it is not library code.
  - Alternatives considered: a `tickets/` package (split before any file is too big); entries in their own public module (two public modules for one feature); the extractor inside the library (ships code that needs the game installed).
- Decided (2026-12-15): `ledger(demo)` is the only public entry; `_TicketTracer` stays private and owns the frame loop (`_TicketTracer(GameState(...)).trace() -> Ledger`). The Pythonic pattern: a module function as the obvious door, the class public only when callers configure, reuse or subclass it (`textwrap.wrap` and `TextWrapper`, `json.loads` and `JSONDecoder`). The tracer has no options, is single use and holds mid-round memory.
  - Alternatives considered: expose `TicketTracer(demo).trace()` (a one-shot object whose constructor and memory become API); `ledger()` owns the loop and calls a per-frame `step()` (two calls in order, for streaming that is not a goal); `Ledger.from_demo()` (a second way to say the same).

### 3. Flags in `GameState` (decided 2026-12-15)

- Decided (2026-12-15): flag ownership is `GameState` state (from `FlagList` and `FlagUpdate`), a plain game fact any map, AAR or bot consumer reads the same way. Which flag is a team's bleed flag is looked up in `tickets` against the committed table, needed only by the bleed rule. The tracer remembers last frame's owners as it does statuses.
  - Alternatives considered: bleed flags in `GameState` too (the core would depend on install-derived data); both in the tracer's memory (the next flag consumer redoes the decoding, including `FlagList` resent mid-demo when a client connects).

### 4. Entries (in progress)

- Decided (2026-12-15): a leaver's ticket is a `Death` with `disconnected=True`, the victim as of the frame before leaving (leaving clears the squad, so squad sums would lose them), `downer` set if they were down. Up then leave: one ticket, a `Death` with no `Down` before it, the only such case, hence the flag. Down then leave: one ticket, the `Down` came earlier. Dead then leave: no ticket. Measured: 418 up-then-leave changes in normal games paired with exactly one ticket. The mod's Python does not kill on disconnect, so the engine does; the counts fit `PlayerDeath` without `PlayerKilled` (inferred, no engine source). `disconnected` over `left`: matches `Status.DISCONNECTED` and reads as an adjective like `revivable`.
  - Alternatives considered: `Death` with the disconnected state (self-describing, squad lost); a separate `Leave` entry (every death count must remember it); `Leave` for up, `Death` for down (two answers to one event).
- Open (2026-12-15): where `candidates` lives on `Down` and `Death`, and whether it is needed. The problem it solves: a ticket whose kind is certain but whose victim is not, for example two down players going dead in one frame and one ticket arriving. Team sums need it counted as a `Death`, per-player sums must not charge either player, and a reader may want to see who it could have been. That case arises only when a change's ticket never comes. On the 54 event demos, 777 changes had no ticket, 430 of them within 60 s of a demo's last case, and the remaining down-to-dead ones clustered in five event demos. Waits on a pub spike: if changes without a ticket and tickets with more candidates than tickets are near zero once the round end is cut, the field is not needed.
  - Options on the table: `candidates` on `Down`, `Death` and `Unexplained` (Claude's pick); `victim` None with no candidates; `Unexplained` with candidates (rejected in the mechanism grill, loses a known kind).
- Found (2026-12-15): when a team hits 0 tickets or time runs out, `endGame` broadcasts "Round is ending...", sets `g_end`, and ends the round 5 s later; `addTickets` returns while `g_end` is set, so downs and deaths in those 5 s cost nothing (`docs/internals/facts.md`).
- Decided (2026-12-15): changes after a team hits 0 or the clock reaches the round length are ignored: no ticket can move, so they say nothing about tickets. Revisit only if they are ever needed to deduce something earlier. The game shows "Round is ending..." for those seconds; the tracker keeps writing until the real end (code), while the viewer does not show them.
- Decided (2026-12-15): hard cases come later. The next slice handles the plain soldier path; ambiguous tickets stay `Unexplained` with candidates until the pub numbers say whether `Down` and `Death` need a `candidates` field.
- Decided (2026-12-15): samples come from pub demos, newest first, without event or one-life demos; event rules and custom configs are noise for the ledger's design.

### 5. Flag table and bleed rule (decided)

- Found (2026-12-15): a demo flag's ID is the map config's `controlPointId` (the tracker packs `getTemplateProperty('ControlPointID')`), and only the active route's flags are listed. `enemyTicketLossWhenCaptured` holds a cost per losing team. A survey of map configs found layers the last-flag rule does not fit, such as Omaha Beach AAS 128, whose three middle flags are worth 35 for both teams; the survey read a local install whose stock maps are unmodified but which also holds custom maps (`docs/internals/facts.md`).
- Decided (2026-12-15): no flag table for now; the table, ID lookup and the area-sum rule go to `issues/backlog.md`. Bleed uses the last flag rule.
- Decided (2026-12-16): a team bleeds, judged at each of its `Tickets` messages, when every flag but its mains is the enemy's, 10 minutes after briefing; a neutral flag the enemy held before counts as the enemy's. Mains are each team's flags at round start with the smallest radius, ties included: Beirut, Adak and Vadso City give team 1 two, Belyaevo Alternative three a side. Simplest timing: no memory of bleed between tickets, so a recap stops it at once. Misses show as `Unexplained`, never as a false `Bleed`; they go to the flag table backlog item. Flag losses are charged the mode's cost (30 AAS, 10 skirmish). Coop and vehicle warfare are not supported.
