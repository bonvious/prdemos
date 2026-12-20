# Tickets

How Project Reality changes team tickets and how the tracker records it. Facts from the PR server python (`mods/pr/python/game/`) that code reading demos relies on.

Values are from `realityconfig_public.py`; other server configs can override them.

## One message per discrete change

Every discrete ticket change goes through `PRGameMode.addTickets(team, delta)` (`realitygamemode.py:230`). It fires `TicketsChanged`, and the tracker writes `TicketsTeam1` / `TicketsTeam2` with the new remaining count (`realitytracker.py:242, 289`). The delta is not written; it is the difference from the previous message for that team.

`addTickets` ignores a zero delta, a team other than 1 or 2, and any change while the round is ending (`g_end`).

## Round end

When a team reaches 0 tickets or time runs out, `endGame` (`realitygamemode.py:179-195`) sets `g_end` and ends the round 5 s later; only then does the tracker write `RoundEnd` and close the file. The game plays on in those 5 s: downs and deaths happen and are written, but take no tickets. Measured on the 120 newest pub AAS demos (2025-2026):

- 98 have a `Tickets` message at 0 or below. `RoundEnd` follows 4.7-5.4 s later, with 0-13 `Kill`s in between. In 19 of them more tickets follow the zero (1-12 messages, the losing team's), all in the same frame as it, never later.
- 21 end with no `Tickets` at 0. In 20, `RoundEnd` comes 5.0-13.9 s after the last `Tickets`: the losing team bled out, which writes no message, so the demo shows the end only as `RoundEnd`. One ended 0.6 s after its last `Tickets` with hundreds left on both sides, likely stopped by an admin.
- 1 has no `RoundEnd`.
- None reached the time limit.


## Sources

| Source | Code | Amount | Team charged |
| --- | --- | --- | --- |
| Soldier wounded (`PlayerKilled`) | `realitygamemode.py:204` | -1 | victim's |
| Soldier gone for good (`PlayerDeath`) | `realitygamemode.py:195` | -1 | victim's |
| Vehicle destroyed | `realitygamemode.py:212` | by vehicle type, below | vehicle's |
| Flag captured | `realityflags.py:388` | `TICKETS_CP` = 30, or the flag's `enemyTicketLossWhenCaptured` | flag's previous owner |
| Ticket bleed | `realityflags.py:132-201` | continuous rate | team with weaker area value, see Ticket bleed |
| Insurgency caches, CNC outposts, objective mode | `gamemodes/*.py` | config values, some positive | per mode |

Consequences:

- A soldier who dies for good costs 2 tickets: down and final death. A revived soldier costs 1. A soldier killed without a wounded state (typically inside an exploding vehicle) costs both in the same moment.
- The attacker never affects tickets. Enemy kills, teamkills and suicides charge the victim's team the same.
- A vehicle loss charges the vehicle's team regardless of the attacker. Wrecks and soldiers are skipped. Only the game's `VehicleDestroyed` event charges: a vehicle the engine deletes without it (the tracker writes its `VehicleDestroyed` at its own update, after the `PlayerUpdate`) costs nothing, while the Higgins boats on Omaha, which fire the event on despawn, cost theirs. The type comes from the root vehicle template via `CONSTANTS.getVehicleType` (substring match on `vehicleTypeMap`).
- A flag costs tickets only on neutralize followed by capture by the same team, charged to the team that held it before (`onCPStatusChange`, `realityflags.py:357-395`). A flag neutral at the start costs nothing on its first capture; a flag won back by its owner costs nothing. The ticket is written right before the capture's `FlagUpdate`. The cost is `TICKETS_CP`, 30 on AAS, 10 on skirmish (`SKIRMISH_TICKETS_CP`, `gamemodes/skirmish.py:45`), 0 on coop, unless the flag overrides it with `enemyTicketLossWhenCaptured` in the map config. The demo does not carry the override.
- A capture and a neutralize each pay 50 teamwork score (`SCORE_CAPTURE`, `SCORE_NEUTRALIZE`, `realityscoring.py:28-29`) to the team's players in the flag's trigger: up, not in a flying vehicle, not on a civilian, pilot or unarmed kit (`realitytriggers.py:155-160`, `gamemodes/cq.py:28-29`). Squad leader and commander bonuses add 25% on top (`addScore`, `realityscoring.py:105`).
- Ticket bleed is applied by the engine through `setTicketChangePerSecond`, not `addTickets`. It produces no message and shows up only as drift between consecutive `Tickets` messages.
- Tickets can rise in some modes (insurgency cache destroyed, `insurgency.py:403`). Ledger deltas are signed.

## Ticket bleed

`updateTicketLoss` (`realityflags.py:132-201`) reruns every 15 s and on flag changes. The rate comes from `calcTicketLossForTeam` (`realitygamemode.py:160`):

- A team bleeds when the enemy's summed `areaValue` is at least 100 and larger than its own. The rate is the map's default loss per minute scaled by the difference / 100.
- A flag whose `takeOverChangePerSecond` is negative, one being capped back, is left out of both sums (`realityflags.py:138`). So recapping an enemy-held bleed flag stops the bleed before the flag falls. An enemy starting to cap a team's own bleed flag changes nothing: the flag gives its owner no `areaValue` (Saaremaa Winter, `gameplayobjects.con`).
- No bleed for the first 10 minutes of a round (`BLEED_ROUNDSTART_DELAY`; coop servers use their own delay).
- Once a team bleeds, a multiplier grows 1.28x per minute after a 2-minute delay, clamped to 0.1-10. Maps with a `dummy_useOldBleedSystem` object keep it at 1 and have no 10-minute delay: the old-system check comes first (`realityflags.py:176`), so they bleed from round start. 13 AAS layers place it, such as Fields of Kassel 64 and 128 and Korbach Offensive 64 and 128 (`_OLD_BLEED_LAYERS` in `tickets.py`).
- A team holding no flags with no living players bleeds at the end-of-round rate instead.

On most AAS layers the `areaValue`s are set so this works out to: a team bleeds while the enemy holds its bleed flag (its last flag, not counting main, valued 1000 or so for the enemy alone), it is not capping it back, and 10 minutes have passed. Other layers give every flag the same value to either team, so any few flags held make the enemy bleed (Fallujah West AAS 64: 35 each, so three). A neutral flag counts for nobody. That is map config, not the rule. A team's main is a flag its config makes uncapturable (`unableToChangeTeam`); a team can have several (Beirut, Adak and Vadso City give team 1 two, Belyaevo's Alternative layer gives each side three), and some maps have uncapturable flags that are not mains (the Falklands). Demos don't carry `areaValue`, `unableToChangeTeam` or cap progress: `FlagListRecord` has ID, owner, position and radius only. prdemos ships the configs' values for the stock AAS layers (`ConfigFlag` in the API reference); cap progress stays unknown.

## Attack markers

`updateObjectives` (`gamemodes/cq.py:147`) places the attack and defend markers, rerun on every capture and neutralize. Flag groups (`supplyGroupId`) sort ascending: team 1 walks them upward and team 2 downward, past each group it holds whole, and the next group is its attack group, none past the last. A team attacks the flags of that group and of group 99 that it does not hold, mains excepted; both teams can attack a neutral flag both can take. A layer without groups has no markers, group 99 included. A take under way finishes even if its flag loses the marker meanwhile: the game checks the marker only on a flag at rest (`realityflags.py:238`). `isBleedFlag` (`realityflags.py:105`) marks the attack flags whose take would make the other team bleed, shown in game with the "revealed" markers, a name shared with insurgency caches.

## Vehicle ticket costs (`C['TICKETS']`)

| Type | Tickets |
| --- | --- |
| Ship | -50 |
| Armor, IFV, Jet, Attack heli | -10 |
| Turboprop | -7 |
| Heli, Recon, AAV, APC | -5 |
| AFV, ALC, Transport | -2 |
| Soldier | -1 |
| Free | 0 |

`prd.vehicle_type` and `prd.ticket_cost` (`_vehicles.py`) port the game's `vehicleTypeMap` (`realityconstants.py`) and this table (`realityconfig_public.py`). The type map is a substring match in order, so a few entries never match: `_apc_m113_logistics` comes after `_apc_m113` and is AFV, not ALC. Types not in the table cost nothing: unknown (parachutes, the C-47, some WW2 guns), static (deployables), asset and UAV. Free boats (`boat` in the name, the RHIBs) cost 0; the Higgins boat is `us_shp_lcvp_logi`, a transport at -2.

## Tracker timing

The tracker writes on two channels (`realitytracker.py:10, 84, 121-132`):

- **Events** (`Kill`, `Revive`, `Tickets`, `VehicleDestroyed`, flag changes) are written the moment the game fires them.
- **State** (`PlayerUpdate`, `VehicleUpdate`: health, alive, seat, squad, position, score) is written as diffs once per update interval (`g_update_interval`, default 0.3 s), followed by a `Ticks` message.

A frame is everything between two `Ticks` messages (called a tick elsewhere in prdemos; see the tick-naming issue). Rules that follow:

- Events relative to events: exact order.
- Events relative to state: up to one frame apart, in either direction.
- A `Kill` is written only when the game knows the attacker (`realitytracker.py:664`), but the soldier ticket is taken regardless. A down with no known attacker, such as a passenger of a destroyed vehicle, shows as a lone `Tickets` -1 plus that player's health going to -2 or 0. The ledger matches it as a `Down` with `attacker=None`.
- State relative to state: same snapshot.

## Health encoding

`PlayerUpdateRecord.health` (`realitytracker.py:473-486`):

- 0-100: soldier alive, damage value.
- -2: soldier exists but damage is out of range. This is the wounded state.
- 0 is also written when the player has no soldier object. After a down this means the final death. An alive soldier below 1 HP is written as 0 too, because the tracker truncates health to an integer; it shows as 0 rewritten every few frames.
- -128: error reading damage.

`is_alive` is `isAlive() and not isManDown()` (`:511`), so it turns false on the down and does not change on the final death. It cannot detect a give-up or bleed-out.

The `deaths` counter skips teamkill victims (`realityscoring.py:511`) while tickets don't, so it can't be used to count final deaths either.

## Score as evidence

`PlayerUpdate.score` is weak corroboration only (`realityscoring.py`):

- Kill points reach the killer when the victim respawns, disconnects or the round ends (`updateKillerCount`), not at the kill.
- Commander and squad leaders get 25% of members' positive points.
- Score is clamped at 0.
- Scoring categories can be disabled by config.
- Capture and neutralize pay 50 teamwork score each to the capturing team's players in the flag's trigger (`onCPCaptured`, `realityscoring.py:544`). Squad leader and commander bonuses add to it, so a squad leader just outside the trigger with 5 or more of their squad capping earns 60 or more and looks like a capper.

Immediate penalties are usable per event: teamkill -8, suicide -8, team damage -4, friendly vehicle destroyed minus vehicle worth.
