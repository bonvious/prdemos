# Ticket ledger

Design: `design.md` in this folder (matching rules, entries, attribution evidence, spike results). Game rules, tracker timing and health encoding: `docs/tickets.md`.

## Problem Statement

After a round, a squad leader or AAR writer wants to know where the tickets went: which players and squads gained the team tickets, which lost them, how much went to flags, bleed, vehicles and own goals. The first attempt was ad-hoc cells in one notebook that tracked game state inline, guessed ticket costs from tables, and reconciled against the real ticket counts by hand. The numbers don't add up, gaps are hard to explain, and the logic can't be reused by the Discord bot or another analysis.

Demos are lossy in places. Some ticket changes can't be pinned on one player, for example when two wounded players die in the same moment. Any honest answer has to show what it doesn't know instead of guessing silently.

## Solution

prdemos gains two things:

- A frame-based `GameState` that turns the message stream into consistent snapshots of players, vehicles and flags.
- A ticket ledger: one call on a demo returns every ticket change of the round as a typed entry with its cause, the players involved and their squads at that moment. Summing, filtering and attribution are left to each analysis.

Every ticket change in the demo appears in the ledger exactly once. What can't be attributed appears as an explicit unexplained entry with candidate players. How credit and blame are assigned (vehicle loss to the driver or the crew, final death to the downer or nobody, and so on) is analysis, not a fact of the demo, so the library takes no side. Entries carry every fact a reading needs (players, their teams and squads, vehicle occupants and seats), so any reading works without re-reading the demo.

## User Stories

1. As an AAR writer, I want every ticket change of a round listed with its cause, so that I can explain how the round was won or lost.
2. As an AAR writer, I want each entry typed by cause, so that summing a team's changes into infantry losses, vehicles, flags or bleed is a one-liner.
3. As an AAR writer, I want per-team totals to always equal the real ticket change of the round, so that I can trust the breakdown.
4. As an AAR writer, I want ticket changes the ledger couldn't attribute shown as their own category, so that I know how much of the picture is missing.
5. As an AAR writer, I want unattributed changes to list the candidate players, so that I can resolve them by watching the demo if it matters.
6. As a squad leader, I want each entry to name the players involved and their squads, so that I can sum what my squad cost and caused.
7. As a squad leader, I want each player's squad recorded at the moment of the event, so that players who switched squads mid-round are counted correctly.
8. As a player, I want every entry naming me as victim, attacker, downer or vehicle occupant, so that I can compute my own credit and cost.
9. As a player, I want each involved player's team recorded, so that teamkills, suicides and friendly vehicle kills can be told apart from losses to the enemy.
10. As an AAR writer, I want going down and the final death counted as two separate ticket events, so that revives and give-ups are reflected correctly.
11. As an AAR writer, I want a revived soldier to cost only one ticket, so that medics' value is visible.
12. As an AAR writer, I want final deaths (bleed-out, give-up, finished off) detected even when the player never respawns, so that end-of-round losses are counted.
13. As an AAR writer, I want a final death to record who downed the player, so that a reading matching the game's own credit is possible.
14. As an AAR writer, I want soldiers killed outright (for example inside an exploding vehicle) to show both tickets, with the down marked as not revivable, so that vehicle deaths aren't undercounted and revive rates aren't skewed.
15. As an AAR writer, I want vehicle losses charged with the game's cost for the vehicle and any bleed folded into the same ticket split off, so that vehicle sums are not inflated by bleed. Custom server costs are not supported (changed 2026-12-15 from the observed amount, which holds the bleed).
16. As an AAR writer, I want every occupant with their seat recorded at the moment of loss, so that a driver-only, crew-based or whole-vehicle reading is possible.
17. As an AAR writer, I want vehicle losses to record the shooter, so that a reading matching the game's kill credit is possible.
18. As an AAR writer, I want flag captures recorded with the observed ticket amount, so that per-flag ticket overrides are respected.
19. As an AAR writer, I want flag losses to name no cappers, so that the ledger doesn't invent facts the demo doesn't record.
20. As an AAR writer, I want area bleed shown as its own category, so that flag control's cost is visible even though the demo has no message for it.
21. As an AAR writer, I want area attacks (artillery) as their own entry type, never a player's down, so that a shared team asset is kept apart from player kills.
22. As an AAR writer, I want the commander recorded on area attack entries, so that the information is there if needed.
23. As an AAR writer, I want mortar kills to stay normal downs with the gunner as attacker, so that player-operated assets are treated like any other weapon.
24. As an analyst, I want entries to carry every fact an attribution reading needs, so that comparing readings never re-reads the demo.
25. As an analyst, I want the game's own credit and cost rules documented with evidence, so that I can choose a reading and explain the numbers to others.
26. As an analyst, I want each ledger entry to carry its frame and time, so that I can jump to that moment in a demo viewer.
27. As an analyst, I want entry types I can match on like protocol messages, so that ledger code reads like the rest of prdemos.
28. As an analyst, I want entries with no meaningless empty fields, so that each type carries exactly what makes sense for its cause.
29. As an analyst, I want entries as plain dataclasses without a dataframe dependency, so that prdemos stays lightweight and I can convert them however I like.
30. As a bot developer, I want one function call from a demo path to a ledger, so that the bot needs no knowledge of matching internals.
31. As a bot developer, I want formatting kept out of the ledger, so that the bot controls its own Discord output.
32. As an analysis author, I want a reusable game state that groups messages into consistent frames, so that I don't rebuild player and vehicle tracking in every notebook.
33. As an analysis author, I want the game state to know each player's team, squad, health, seat and commander status, so that common questions need no custom tracking.
34. As an analysis author, I want the game state to know each vehicle's team, type and occupants, so that vehicle analyses start from a correct base.
35. As an analysis author, I want the game state to know each flag's owner and neutralize history, so that capture logic is shared.
36. As an analysis author, I want the game state to be a forward-only iterator, so that it stays fast and simple.
37. As a user of non-AAS demos, I want the ledger not to crash on insurgency, skirmish or other modes, so that bulk processing doesn't break.
38. As a user of non-AAS demos, I want mode-specific ticket changes to land in the unexplained category until supported, so that missing support is visible rather than wrong.
39. As a maintainer, I want the tracker's timing quirk (events and state up to one frame apart) handled in one place, so that matching rules don't each reinvent it.
40. As a maintainer, I want matching rules testable on hand-built inputs without a real demo, so that each rule is pinned by a test.
41. As a maintainer, I want the health field's special values documented on the message type, so that other analyses don't misread wounded and dead players.
42. As a maintainer, I want the vehicle ticket cost table checked against the game's own vehicle type map, so that cost lookups elsewhere in prdemos are correct.

## Implementation Decisions

### Modules

- **GameState (new, deep).** Interface: construct over a message stream, then iterate `advance()`, which yields each step's messages and updates the state. The state exposes its frame number and time in seconds. After each step, the game state holds live player, vehicle and flag objects, updated in place. It hides diff merging, commander detection and squad tracking. It is forward-only, with no seeking or history. It tracks only what the ledger needs: players (team, squad, health, seat, commander), vehicles (team, type, occupants) and flags (owner, neutralize history). Feature toggles are deferred until a second consumer exists.
- **tickets (new, deep).** Public interface: a `ledger(demo)` function and the entry classes. It is reached as a submodule of the prdemos namespace. Internally it has two seams:
  - Capture walks the game state once and records per-frame facts: messages, health transitions, `PlayerSnapshot`s of involved players and flag owners.
  - Match turns those facts into entries. It is a pure function and may make as many passes as it needs.
- **Ledger (new, inside tickets).** Holds the ordered entries. No views and no attribution: those are analysis and live with each consumer.
- **Vehicle data (modified).** The ticket cost patterns get checked against the game's vehicle type map, and an area-attack weapon constant is added (artillery only, not deployable mortars).
- **Messages (modified, docs only).** The player health field documents -2 as wounded, 0 as no soldier object, and -128 as a read error.

### Ledger construction

- It is anchored on `Tickets` messages. The game writes exactly one per discrete ticket change, so the entries made from one message add up to its delta. A message usually yields one entry; a known cost plus bleed drift yields two. Its delta is the difference from the previous message of that team.
- Bleed is the drift between consecutive `Tickets` messages. It becomes its own entries, attributed to the team.
- Construction is eager: the whole demo is read, then matching runs.
- An internal consistency check (entries sum to the start-to-end change per team) is an assertion, because a failure is a bug.

### Matching rules

- Events are paired with events exactly, and events with state within one frame either way. A frame is the group of messages between two `Ticks` messages.
- A `Kill` with -1 is a down.
- A health change from -2 to 0 within one frame of an unmatched -1 is a final death, credited to whoever downed the player.
- A health change from healthy to 0 without a ticket is not a death.
- A `Kill` straight to health 0 produces a down marked not revivable and a death in the same frame.
- A vehicle destruction of that team's vehicle is a vehicle loss.
- A flag neutralized and then captured by the other team is a flag loss, using the observed delta.
- A `Kill` with an artillery weapon is an area attack. The attacker is the commander.
- Two players reaching 0 in the same frame with one ticket, or any other leftover, becomes an unexplained entry with candidates.

### Entry types

- One base type with frame, time, team, signed delta and remaining tickets.
- One subtype per cause: down, death, vehicle loss, flag loss, area attack, bleed, unexplained.
- All are frozen, slotted and keyword-only dataclasses, consistent with the message classes.
- Player-involving entries carry the team and squad of each involved player at that moment. Vehicle losses carry their casualties (everyone inside) with seat number and seat name.
- Own goals are not stored. An analysis derives them from the recorded teams.
- "Frame" and "time" are used instead of "tick", which is ambiguous in prdemos (tracked separately in the tick-naming issue). A frame is the state at a moment, as in film, not the messages that produced it.

### Attribution

- Not in the library. Each analysis (notebook, bot) picks its own reading.
- The design doc records common readings and the game's own rules as evidence.

### Scope by game mode

- AAS (the game's "cq") is supported.
- Insurgency comes later. Skirmish comes if needed.
- Every other mode must parse without crashing, with unknown changes going to unexplained entries.

## Testing Decisions

- Good tests check external behavior: given a sequence of frames, assert which entries come out. No tests that restate dataclass definitions or language behavior for coverage.
- **Matching:** one test per rule on hand-built inputs. Cases:
  - a down
  - a revive costing one ticket
  - a final death in the same frame, and one in the next frame
  - an outright death (down not revivable)
  - a healthy player dropping to 0 without a ticket
  - two simultaneous final deaths becoming unexplained
  - a vehicle loss with casualties and a wreck
  - a flag neutralize then capture, and a neutralize alone
  - an artillery kill vs. a mortar kill
  - bleed drift
- **GameState:** commander detection, a squad change mid-round reflected in snapshots, and occupant tracking.
- **Prior art:** the parser tests build synthetic binary messages and assert the parsed result. The ledger tests follow the same style with synthetic message streams.
- **A committed real demo as a golden test:** decide later.

## Out of Scope

- Insurgency, skirmish and other mode-specific ticket rules.
- Attributing area attacks to the requesting squad leader. Markers could hint at it, but it isn't worth it.
- Inferring flag cappers from positions. The data stays available for a later analysis.
- Attribution policies and per-team, per-player or per-squad views. These are analysis. They live in notebooks or the bot, and move to a shared module only once two consumers want the same reading.
- Seeking or random access in `GameState`.
- Feature toggles in `GameState`.
- Live streaming from a running server.
- Discord or notebook formatting.
- Renaming `Ticks` (separate tick-naming issue).
- Using score as evidence beyond optional corroboration.

## Further Notes

- Facts observed in one 64-player AAS demo (the one-frame lag on about 7% of final deaths, the share of outright deaths, commander detection) should be confirmed on more demos during implementation.
- Idea, not part of this spec: a `ticket-audit` command that runs the ledger over a demo collection and reports the unexplained share per demo, as a regression check.
- The analysis notebook that started this keeps its own cells until the ledger exists. Afterwards it should switch to the library.

Closed 2026-12-20 with every slice done but slice 11, which moved out to `issues/2026-12-13_spike_ledger-hard-cases.md`.
