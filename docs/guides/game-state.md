# game state (in development)

## GameState

```python
state = prd.GameState.read("tracker.PRdemo")
peak = 0
for _ in state:  # step frame by frame
    peak = max(peak, len(state.players))
print(peak, "players at most;", len(state.round_fobs), "FOBs")
```

`prd.GameState.read(path)` reads a demo file; `prd.GameState(messages)` takes messages already read, such as `prd.parse(data)` or a filtered stream. Either way it is a round as of one moment: its players, vehicles, FOBs, rallies and flags, updated in place as it walks the demo one frame at a time. A frame is everything between two `Ticks`: `state.frame` counts the `Ticks` seen and `state.time` is seconds since the first message. `state.grid` is the map grid (`prd.MapGrid`), from `ServerDetails.map_size`, and None if the demo omits it.

`state.clock` is the seconds left on the round clock, the countdown the tracker viewer shows: the time limit plus the briefing, counted down from the demo's start, so it reads the time limit as the briefing ends. `state.clock_text` is the same as the viewer prints it, `4:04:59`, rounded down to the second. None before `ServerDetails`. The briefing part is the viewer's convention, unverified against the in-game timer.

`GameState` is an iterator, not an iterable: one pass, forward only, no seeking. Each step applies the next frame, so `next(state)` takes one step and a `for` loop walks the round. A second loop continues where the first stopped instead of replaying the round.

Each step also returns that frame's messages as a tuple: the events of the frame, such as a `Kill` or a `FobAdd`, for when you need them. The state is already updated by them. Name the loop variable `_` when you don't.

## Players

- `state.players` holds the players connected now, `state.everyone` everyone who connected this round, departed players included. Departed players are those in `everyone` but not in `players`.
- A `Player` is the person, updated in place each frame: `player.team`, `player.health` and so on are true now. Read-only: `GameState` writes it. `player.snapshot()` gives a frozen `PlayerSnapshot` with the same fields, which stays true to its moment; keep one to remember how a player was. It is the same object until a field changes, so taking one every frame is cheap.
- `player.position` is where the player is, or None before the tracker wrote it: the vehicle's position when in one, written only when it moves. A snapshot keeps it, so a moving player gets a new snapshot nearly every frame.
- `player.rotation` is the camera yaw in whole degrees as written, None before the first: the vehicle camera's when in one, written only when it changes. A snapshot keeps it.
- A reconnect brings back the same `Player`, so `is` compares people. Players are keyed by nick, the name without the clan prefix: unique among connected players, and kept when a player comes back under another prefix. `player.prefix` is the prefix, "" without one, and `player.name` the name as written; a snapshot has them too.
- `player.id` is the current slot, or the last one after leaving. Slots are reused by other players, so the id is not an identity. `state.player(id)` resolves a slot in the current frame's messages to whoever holds it now.
- `player.status` says where the soldier is: `prd.Status.UP`, `DOWN` (can be revived), `DEAD` (spawn screen, after a death or before the first spawn) or `DISCONNECTED`. Trust it over `health`: the tracker writes health truncated, so a soldier up below 1 HP reads 0, and -2 for a man down.
- `player.kit` is the kit template the soldier wears, as written (`cf_officer`, `cf_medic_alt`), None before the first. The tracker writes it only while up and keeps it through down and death, so read it with `status`: on a dead player it is the kit last worn. Leaving clears it. `KitAllocated` is a different thing: the game fires it only for limited kits, as requested, not as worn.
- `player.team_squad` is the squad as rallies, squad names and SL orders name it, a `TeamSquad` to compare with their `team_squad`; None without a team or a squad, the commander included, as those messages only name squads 1-9.
- A field the tracker never wrote holds the tracker's own default: 0 for team, squad, health and the score counters, `DEAD` for status.
- `player.vehicle` is the live `Vehicle` the player is in, None on foot, with `seat_number` and `seat_name`. In a snapshot, `vehicle` is a `VehicleSeat`: the vehicle's id and the seat, never the live vehicle. The seat number is a kind, not an index: 0 driver or pilot, 1 a gun, cupola or UAV, 2 any other seat.
- A departed player has no soldier, no vehicle and no squad, which the game does to a leaving player and the tracker doesn't write. Team and score counters stay as last written.

## Vehicles

- `state.vehicles` holds the vehicles in play now. `state.round_vehicles` is a dict of every vehicle of the round by id, destroyed ones included: read it, don't change it. The id is the tracker's counter: unique within the round, never reused, and what raw messages refer to.
- The tracker knows a vehicle only once someone has entered it, or a deployable once it is built. A vehicle nobody entered is not in the state, and its loss writes no message.
- A `Vehicle` is updated in place, like a `Player`: `name` (the root template, lowercased), `type` (the game's `VehicleType`, see `docs/guides/vehicles.md`), `team`, `health` (as written: -1 a wreck), `occupants` (the `Player`s inside, in order of getting in) and `last_driver` (the last player in seat 0, kept after they get out).
- `vehicle.destroyed` is the vehicle as of its `VehicleDestroyed` message, a frozen `VehicleSnapshot` with who was inside and their seats; None while in play. It is taken at the message because the frame's `PlayerUpdate`, written after it, already has the occupants out. The tracker writes the same message when it removes a vehicle without a destruction: a deployable taken down, or a vehicle that vanished from the engine, as on some despawns. `vehicle.vanished` is True for the latter: the tracker found it gone at its own update and wrote the message after the frame's `PlayerUpdate`, so no game event destroyed it and no ticket was taken.
- `vehicle.snapshot()` gives a `VehicleSnapshot` at any moment: the vehicle's fields, its occupants and last driver as `PlayerSnapshot`s, and `is_wreck`.

## FOBs

- `state.fobs` holds the FOBs standing now. `state.round_fobs` is a dict of every FOB of the round by id, removed ones included: read it, don't change it. The id is the engine's object id, not repeated within a round in 80 demos checked.
- A `Fob` has `id`, `team`, `position` (it never moves), `added` and `removed`, both in seconds like `state.time`; `removed` is None while it stands. How long a FOB stood is `removed - added`.
- The demo starts with every FOB standing then, so a FOB added at the demo's start was built before it, not at that moment.
- The demo writes no builder and no spawns, and does not say why a FOB was removed.

## Rallies

- `state.rallies` holds the rallies standing now, a read-only dict by `TeamSquad`: a squad has one rally at most, and the game removes it before placing the next. Squad 0 is the commander's rally. `state.round_rallies` lists every rally of the round in order of placing, removed ones included: read it, don't change it.
- A `Rally` has `team_squad`, `position` (it never moves), `added` and `removed`, both in seconds like `state.time`; `removed` is None while it stands.
- Unlike FOBs, a rally standing when the demo starts is never written: the tracker's dump of standing rallies fails. Its removal is skipped, so such a rally is missing from the state. Demos that start with the round have none.

## Flags

- `state.flags` holds the round's flags in the order the tracker listed them; `state.flag(id)` finds one by its id, the map's `ControlPointID`. The tracker lists them once, at round start, and writes each neutralize and capture after that. Flags never move.
- A `Flag` is updated in place: `id`, `position`, `radius`, `owner` (0 neutral, else the team holding it) and `last_owner`.
- `last_owner` is the team that held the flag before it last went neutral, kept through the capture that follows; None while it never has. The game takes tickets from it when the other team captures, so a flag neutral at the start costs nothing on its first capture, and a flag won back by its owner costs nothing.
- `flag.config` is the flag as its layer's config sets it, a `ConfigFlag`: `position`, `area` (the area value per team, team 1 first), `cost` (the tickets each team loses when the flag is captured from it, team 1 first; None for the mode's cost), `group`, `keep` and `route` (from `supplyGroupId`) and `uncapturable` (a main). None when the layer is unknown.

### Known layers

prdemos ships a flag table of the stock AAS layers, the maps in the official map gallery's list, read from the game's configs. A round's layer is known when its flags fit the table: each flag at its config position (2 m tolerance, the demo writes whole metres), every main present, and the flags one pick the game could make (route 0 plus one random route, each group's kept count). The tracker lists only the flags the game kept, so the picks show in the demo. Custom maps, other modes and older layouts are unknown, and the fields below are None on them.

- `flag.attackers` is the set of teams with an attack marker on the flag now, empty when nobody attacks it. Both teams on a neutral flag both can take. As `updateObjectives` (`gamemodes/cq.py:147`): groups sort ascending, team 1 walks them upward and team 2 downward, past each group it holds whole; the next group is its attack group, none past the last. A team attacks the flags of that group and of group 99 that it does not hold, mains excepted. A layer without groups has no markers, group 99 included.
- `flag.defender` is the team with a defend marker on it: the owner, when the enemy attacks it. None on a neutral flag or one nobody attacks.
- Players call a flag active when it has any marker, attack or defend. An attack marker is where a team can start a take; a take under way finishes even if its flag loses the marker meanwhile, as the game checks only a flag at rest (`realityflags.py:238`).
- `flag.bleed_target_for` is the set of attackers whose take of the flag would make the other team bleed (`isBleedFlag`, `realityflags.py:105`). The game shows them with its "revealed" markers, a name shared with insurgency caches.
- `state.bleeding_team` is the team the flags make bleed, 0 for none: each team sums the area value its config gives it over the flags it holds, and a team bleeds when the enemy's sum is at least 100 and larger than its own (`docs/tickets.md`, Ticket bleed). Only one team can. It ignores the round's 10-minute delay, which the game applies as a multiplier of 0. It also misses two cases the demo does not show: a flag being drained back leaves both sums, so the game can stop a bleed before the flag falls, and a team with no flag and no soldier alive bleeds at the end rate, as when a capturable main falls.
- All of these are set when the flags are listed and after each owner change, as the game reruns them on every capture and neutralize.
