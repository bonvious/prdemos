# Grill: how the ledger turns a demo into entries

Status: decided (2026-12-15), moved into the ledger design. Settles the mechanism of `tickets.ledger()`; the result goes into `issues/2026-12-13_ticket-ledger/design.md` and the code follows it.

Why: the mechanism was written during implementation, not designed. It shows: "health 0 = dead" was assumed and is wrong (the tracker truncates health, so an alive soldier below 1 HP is written as 0), leavers alive were missed, and each new finding becomes another special case in a per-ticket search.

## Triage

What `design.md` already holds, and where it came from:

| Branch | State | Source |
| --- | --- | --- |
| One `Tickets` message = one ticket event (anchoring) | decided | grill |
| Entry types and their fields | decided | grill, slices 2c and player-tag |
| Attribution is analysis, not ledger | decided | grill |
| Lossy demos: `Unexplained`, never a guess | decided | grill |
| One pass over `GameState` collecting facts, then matching in passes | written, never discussed | Claude, module sketch |
| Matching per ticket: search the ticket's frame for a cause | written, never discussed | Claude |
| Kill pays for the message right before its ticket | implemented, never discussed | Claude |
| Health drop pairs with a ticket within ±1 frame | written, never discussed | Claude |
| Soldier status read from health alone (0 = dead) | implemented, wrong: the tracker also writes `is_alive` (False when wounded or dead), parsed but dropped by `GameState` | Claude |
| Leaving alive or wounded costs a ticket | found, not designed | spike (`2d-leavers.md`) |
| Bleed as a residual, windowed by flag state | written, half discussed | grill and Claude |

Order of the grill, each depending on the one before:

1. Model: what the ledger tracks to explain a soldier's ticket (per ticket search vs per soldier life)
2. Soldier status: what evidence says a soldier is alive, wounded, dead or gone, given truncated health
3. Pairing: how costly transitions meet `Tickets` messages (order, window, ambiguity)
4. Pipeline: passes, what is kept between them, streaming or eager
5. Non-soldier causes in the same model: vehicles, flags, area attacks
6. Residual: bleed and `Unexplained`

## Answers

(filled in as each branch settles)

### 1. Model (decided 2026-12-14)

Per soldier life, not per ticket search. `GameState` works out each player's status (alive, wounded, dead) from the alive flag plus health and carries the history later entries need. Each costly status change is an item: down, outright death (two tickets), down to dead, leaving alive, leaving wounded. Tickets pair with items of their team locally: the ticket's frame and the two frames before. The capture/match split and the ±1 frame search are replaced, details in branches 3 and 4.

### 2. Soldier status (decided 2026-12-14)

- `PlayerState.status` is stored, a `StrEnum`: `up`, `down`, `dead`, `disconnected`. `up` over `alive`: a downed soldier is alive too, and the protocol's `is_alive` means something else. Stored, not derived: the raw fields mislead (`is_alive` is False for a revivable player, health 0 can be an alive soldier below 1 HP).
- `down` over "wounded": anyone hit is wounded; down matches the game's `isManDown` and the `Down` entry.
- `dead` covers the spawn screen, whether after a death or before the first spawn. A separate "unspawned" would need history and edge cases (round start, team switch, reconnect) for analyses that join and death times already answer.
- `disconnected` makes a leaver's frozen state self-describing.
- `is_alive` is not kept on `PlayerState`: it duplicates the status under a misleading name, and the raw record still has it.
- `health` is kept as written, with its traps documented; `status` is the field to trust.
- Implemented 2026-12-14 (`Status` in `_game_state.py`, tests in `TestStatus`); ledger counts unchanged. `tag` renamed to `prefix` along with it.
- `StrEnum` over `Literal`: ty catches a wrong literal passed or assigned, not one compared or matched (`s == "daed"`, `case "wonded":`), and readers in notebooks may run no type checker. Members equal their strings for printing and JSON.

Evidence: `scripts/spikes/status_change_tickets.py`. With status from the alive flag plus health, a costly change pairs with its ticket in the same frame, or 1-2 frames before for down to dead. Unpaired -1 tickets: 1, 0, 1 on the three demos. No soldier ticket needs a search beyond 2 frames. Facts reaching further back (who downed a dead player, a flag's neutralize, a vehicle's last driver, whether a team may bleed) are history that state carries, not a search.

Amended 2026-12-15: a down can be written with health 0 instead of -2 (`docs/internals/facts.md`), so `Status` reads it as dead until a revive or respawn. Rare (1 in 156 such cases in Burning Sands 2026-12-06). Left as is: tracker clunkiness; its later death ticket stays `Unexplained`. The ticket count in its frame (one for a down, two for an insta death) could tell them apart if it ever matters.

### 3. Pairing (decided 2026-12-15)

- Decided: a `Kill` finds its change by victim in the same frame and adds attacker and weapon to it; pairing does not rely on the `Kill` being the message right before the ticket.
- Known: a ticket never needs later information. Within a frame events come first and `PlayerUpdate` last, and across frames a change comes in its ticket's frame or before it, never after. So an unmatched ticket is final as `Unexplained` at the end of its frame, and entries come out in ticket order.
- Decided: the ledger remembers each player's status from the previous frame itself and compares after each frame; a nick it remembers that is no longer in `players` has left. `GameState` gets no change list. Principle: keep work out of the core, or at least in the `tickets` module, until moving it makes sense: it is a fact of the game rather than one analysis's reading, means the same to every consumer, and is easy to get wrong when redone. A count of consumers alone is not the test. Decoding the tracker (`Status`) passes it and stays core.
- The ledger anchors on each `Tickets` message, not on a team's per-frame change: the tracker writes a message per ticket change, so two -1s in one frame stay two events. A per-frame ticket change is still a fine view for other analyses; the messages remain. Whether `GameState` tracks team tickets is left to the principle above.
- Decided (2026-12-15): an entry carries its ticket's frame, and the ledger is in ticket order. Every entry has a ticket, including `Unexplained` and bleed, while not every entry has a status change; `remaining` stays monotonic. The status change frame can be added once an analysis needs it.
  - Alternatives considered: the status change frame (entries without a change, like `Unexplained` and bleed, would fall back to the ticket frame, so the field would mean different things); both frames (only once an analysis needs sub-second timing). Ordering by the change frame instead (C) needs output held back and re-sorted, and `remaining` jumps around.
- Decided (2026-12-15): a ticket is final at the end of its frame, paired or `Unexplained` with `candidates`; no entry is ever revised. A status change waits up to 2 frames for its ticket (measured: `docs/internals/facts.md`). The ledger is returned in ticket position order (frame, then message index); today entries come out in that order, so there is no sort. If a hindsight rule ever earns its place (a ticket cleared up by a later fact, such as a down written with health 0 who respawns without a revive), it resolves during the pass and appends, and the sort comes with it. Not needed now: the one known case is rare tracker clunkiness. Streaming is not a goal. Evidence: `issues/2026-12-14_spike_true-death-lead.md`, cases: `docs/internals/ticket-cases.md`.
  - Alternatives considered for facts that clear up later: (A, chosen) final at frame end, unclear stays `Unexplained`; (B) a refine pass over finished entries, dropped because the clearing fact (a respawn) is not an entry, so it would need a second walk; (C) collect everything, then match (the old capture/match), built for cases we do not have; (D) mutable entries revised in place, a cost every consumer pays; (E) unclear tickets held aside and placed by ticket position once clear, the path if a hindsight rule earns its place; (F) any internal order, sorted on return, which is how E would work; the sort is skipped until then (0.06 ms for 3,000 already sorted entries, against about 3 s to read a demo).
- Decided (2026-12-15): when tickets and candidates do not match one to one, nothing is guessed. A ticket right after a `Kill` goes to that `Kill`'s victim (certain). Otherwise, if every candidate is the same kind, the entry is that kind with the victim `None` and the candidates attached; if the kind is unknown (candidates of different kinds, or none), it is `Unexplained` with its team and candidates. Per-player sums skip a `None` victim, team sums include it. When counts match, every -1 is interchangeable, so which message goes to whom does not matter. Timing narrows kinds: a down's ticket is in its change's frame (24,896 of 24,916 in 54 demos, the rest 1 frame later), so a ticket 1-2 frames after a change is almost always a waiting down to dead. A down not visible as a status change has never been seen (proposed by the user from watching demos; consistent with only 34 unpaired tickets in 53 non-one-life demos).
  - Alternatives considered: kill first, then same frame, then oldest (or newest) waiting change, which guesses a victim; everything ambiguous as `Unexplained`, which loses a known kind; measuring first, not needed since the rule never guesses.

### 4. Pipeline (decided 2026-12-15)

One pass over `GameState.advance()`: per frame, read the `Kill` and `Tickets` messages, compare statuses with the previous frame, pair, emit. Memory carried forward: last frame's statuses, changes waiting up to 2 frames, who downed whom. Streaming is not a goal; the result is the whole demo. Caveat from the user: a later need may call for earlier information that was not kept; revisit then.
- Alternatives considered: collect facts, then match (the current capture/match, with `_KillFact`, `_StatusDrop`, `_TicketsReading` kept only to pair later); one pass per cause (soldiers, vehicles, flags) merged by ticket position, where every pass reads the same `Tickets` and must agree on claims.

### 5. Non-soldier causes (decided 2026-12-15)

- Decided (2026-12-15): a vehicle or flag ticket pairs with its evidence message in the same frame: `VehicleDestroyed` (before the ticket) or `FlagUpdate` (after it). The cost is checked against the config table, never used to pair. Custom ticket configs are not supported; nobody changes vehicle costs, flag costs sometimes. Evidence: `scripts/spikes/big_loss_evidence.py`, 137 losses on three demos, all in the same frame.
  - Alternatives considered: by size alone (breaks on custom costs, cannot name the vehicle); evidence and cost both required (custom configs would flood `Unexplained`); measure first (done, quickly).
- Found (2026-12-15): in AAS the only ticket takers in the Python are soldier downs and deaths, vehicles and flags (`addTickets`). Bleed has no message and folds into the next `Tickets` delta, as `docs/tickets.md` (Ticket bleed) and the ledger design already say.
- Decided (2026-12-15): area attacks are a weapon like any other. The ledger keeps the `Kill` as the tracker writes it (commander as attacker). Crediting, such as "team, never a player", is a contribution rule in analysis, not a ledger fact.

### 6. When a team bleeds (decided 2026-12-15)

- Found (2026-12-15): a team bleeds only while the enemy holds its bleed flag, the team is not capping it back, and 10 minutes of the round have passed. The bleed flag is the team's last flag, not counting main. Verified against the map config: on Saaremaa Winter AAS 64 exactly two flags carry an `areaValue`, each for the enemy (`bunker_2`: `areaValueTeam2 1000`; `checkpoint_1`: `areaValueTeam1 1000`). A neutral flag counts for nobody, and the bleed flag gives its owner no value, so an enemy starting to cap it does not start the bleed. Recapping does stop it (`realityflags.py:138`), with no message.
- Found (2026-12-15): the demo cannot name the bleed flag. The tracker writes ID, owner, position and radius per flag (`realitytracker.py:930-949`), and writes them from a `set`, so their order is hash order, not route order. Two pub games of one layer listed the same six flags in different orders.
- Decided (2026-12-15): bleed flags come from a table committed to the repo, extracted once from the game install's map configs (`gameplayobjects.con`, `areaValueTeamN`), keyed by layer, matched to demo flags by position. On a layer missing from the table no team is treated as bleeding, so its drift shows as `Unexplained`.
  - Alternatives considered: read the install at run time (every user needs the game installed); "last flag not counting main" by distance from main on the demo alone (agrees on the three demos checked, but is a heuristic); infer from drift (circular).
- Decided (2026-12-15): while a team bleeds, a `Tickets` message with no evidence stays whole as `Unexplained`, its drift included. Bleed never writes a message (`addTickets` is the only source of `TicketsChanged`), so the message has a cause of its own, and its size is lost: the event carries the discrete amount, the tracker writes only the remaining count. Only a residual on top of an explained message becomes `Bleed`. Seen 3 to 5 times per team per game on Saaremaa Winter.
  - Alternatives considered: whole delta `Bleed` (missed deaths vanish where most dying happens); split by the computed bleed rate (needs per-layer loss rate, off by about a tick); split by neighbouring residuals; assume a soldier (-1 `Unexplained`, rest `Bleed`).
