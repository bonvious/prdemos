# Facts about the game and the tracker

One line per fact the library relies on or that came up while building it. Status is one of: verified (checked in game code or on demos), believed (expected, not checked), unknown (open question), refuted. Facts that need a real measurement get a spike issue instead and a line here pointing to it.

Game code references are to the game's own python files (`realitytracker.py`, `realitygamemode.py`, ...).

| Fact | Status | Evidence |
|---|---|---|
| A `Kill` is written right before its `Tickets`, with nothing in between | verified | Tracker's `PlayerKilled` listener has priority 1 and listeners run synchronously (`realitytracker.py:373`, `realitygamemode.py:67`); 0 exceptions on 30+ demos |
| Within a frame, events come first and `PlayerUpdate`/`VehicleUpdate` last, right before `Ticks` | verified | Events are written when the game fires them; `onTrackerTick` writes every state diff, then the `Tick` (`realitytracker.py:121-132`) |
| A true death (wounded to dead) writes no event: only a lone `Tickets` -1 and a health change from -2 to 0 | verified | Tracker code writes nothing for it; matched by health on 8 demos |
| The health change of a true death can appear one frame before its ticket | unknown | Spike measurement was flawed, see `issues/2026-12-14_bug_unmatched-final-deaths.md` |
| A wounded player who disconnects costs their team a ticket | believed | Not checked in code or demos |
| The game does not clamp tickets at 0 | verified | `addTickets` (`realitygamemode.py:230`); a -30 flag capture against 24 tickets in a demo |
| Bleed can start 10 minutes after round start (15 on coop) | verified | `BLEED_ROUNDSTART_DELAY` (`realityflags.py:11`), counted from `roundStartTime` |
| The demo starts when the round goes live (briefing start), and bleed can start `briefing_time` + 600 s into it | verified | Tracker opens the file at `GameStatus.Playing` (`realitytracker.py:68-80`); flags set `roundStartTime = now + STARTDELAY` at the same status (`realityflags.py:40`); `briefing_time` is `STARTDELAY` (`realitytracker.py:255`). Values seen: 240 and 300 |
| A `Kill` can come with no ticket loss (bugged map, team at 0) | verified | A 2026 demo where 330 downs of a team starting at 4 tickets cost nothing |
| Insurgency starting at 3-5 tickets is normal (the cache count) | believed | Player knowledge |
| Kill points arrive when the victim respawns, disconnects or the round ends, not at the kill | verified | `realityscoring.py:384`, `:378`, `:351` |
| A revive clears the killer, so the kill scores nothing | verified | `realityscoring.py:526` |
| Damage scores nothing, except the team-damage penalty | verified | `realityscoring.py` |
| Destroying an enemy vehicle scores its worth at once, only if it has restricted seats | verified | `WORTHSCHEMA`, `realityscoring.py:897-907` |
| A FOB scores 0 when destroyed | believed | Follows from the restricted-seats rule, not checked on demos |
| Score is cached on disconnect and restored on reconnect | verified | `realityscoring.py` |
| The game's `deaths` counter skips teamkill victims | verified | `realityscoring.py` |
| Unknown message types are yielded as `UnknownMessage`, not raised | verified | `_parser.py:612` |
| Demos stopped with `!runnext` end with a `RoundEnd` | unknown | Not checked |
| The tracker writes no `Kill` when the game knows no attacker, but the game still takes the soldier ticket | verified | `onPlayerKilled` returns early without an attacker (`realitytracker.py:664`); `onPlayerKilledTicket` charges regardless (`realitygamemode.py:204`); lone -1s with a same-frame health change to -2 on demos, e.g. vehicle passengers |
| A true death takes its ticket through the game's `PlayerDeath` handler | verified | `onPlayerDeathTicket` (`realitygamemode.py:196`) |
| Health -128 (the game gave no health for an existing soldier) is rare | verified | 0 of about 70,000 health updates on the PRTA Falcon 2020, Alliance Yamalia 2026 and U777 Burning Sands 2024 demos |
| Health 0 is written when the player has no soldier: dead and not yet respawned, or never spawned | verified | `realitytracker.py:473-482`, `getDefaultVehicle()` is None |
