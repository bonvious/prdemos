# Tickets

How Project Reality changes team tickets and how the tracker records it. Facts from the PR server python (`mods/pr/python/game/`) that code reading demos relies on.

Values are from `realityconfig_public.py`; other server configs can override them.

## One message per discrete change

Every discrete ticket change goes through `PRGameMode.addTickets(team, delta)` (`realitygamemode.py:230`). It fires `TicketsChanged`, and the tracker writes `TicketsTeam1` / `TicketsTeam2` with the new remaining count (`realitytracker.py:242, 289`). The delta is not written; it is the difference from the previous message for that team.

`addTickets` ignores a zero delta, a team other than 1 or 2, and any change during the 5 s round-ending window (`g_end`).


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
- A vehicle loss charges the vehicle's team regardless of the attacker. Wrecks and soldiers are skipped. The type comes from the root vehicle template via `CONSTANTS.getVehicleType` (substring match on `vehicleTypeMap`).
- A flag costs tickets only on neutralize followed by capture by the same team. Per-flag overrides exist, so the ledger takes the amount from the observed delta, not from a constant.
- Ticket bleed is applied by the engine through `setTicketChangePerSecond`, not `addTickets`. It produces no message and shows up only as drift between consecutive `Tickets` messages.
- Tickets can rise in some modes (insurgency cache destroyed, `insurgency.py:403`). Ledger deltas are signed.

## Ticket bleed

`updateTicketLoss` (`realityflags.py:132-201`) reruns every 15 s and on flag changes. The rate comes from `calcTicketLossForTeam` (`realitygamemode.py:160`):

- A team bleeds when the enemy's summed `areaValue` is at least 100 and larger than its own. The rate is the map's default loss per minute scaled by the difference / 100.
- A flag whose `takeOverChangePerSecond` is negative is left out of both sums (`realityflags.py:138`). That rate turns negative as soon as an enemy starts capping it, so a flag stops counting for its owner when the cap starts, not when it falls. On a team's last flag this starts the bleed while the team still holds it. Older game versions may not have this.
- No bleed for the first 10 minutes of a round (`BLEED_ROUNDSTART_DELAY`; coop servers use their own delay).
- Once a team bleeds, a multiplier grows 1.28x per minute after a 2-minute delay, clamped to 0.1-10. Maps with a `dummy_useOldBleedSystem` object keep it at 1.
- A team holding no flags with no living players bleeds at the end-of-round rate instead.

On many maps the `areaValue`s are set so this works out to "bleeding once the last flag is lost or being capped". That is map config, not the rule. Demos don't carry `areaValue` or cap progress: `FlagListRecord` has owner, position and radius only.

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

`get_ticket_cost` in `_vehicles.py` uses its own pattern list. It should be checked against `vehicleTypeMap` in `realityconstants.py`. The ledger itself does not depend on it.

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

Immediate penalties are usable per event: teamkill -8, suicide -8, team damage -4, friendly vehicle destroyed minus vehicle worth.
