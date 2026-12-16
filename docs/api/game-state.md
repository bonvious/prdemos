# game state (in development)

## GameState

```python
state = prd.GameState(prd.read("tracker.PRdemo"))
for messages in state.advance():
    print(state.frame, state.time, len(messages))
```

`prd.GameState(messages)` walks a demo one frame at a time. A frame is the messages between two `Ticks`. Each step of `advance()` yields that frame's messages as a tuple, with the state already updated by them: `state.frame` counts the `Ticks` seen and `state.time` is seconds since the first message. Forward only, no seeking.

## Players

- `state.players` holds the players connected now, `state.everyone` everyone who connected this round, departed players included. Departed players are those in `everyone` but not in `players`.
- A `Player` is the person, updated in place each frame: `player.team`, `player.health` and so on are true now. Read-only: `GameState` writes it. `player.snapshot()` gives a frozen `PlayerSnapshot` with the same fields, which stays true to its moment; keep one to remember how a player was. It is the same object until a field changes, so taking one every frame is cheap.
- `player.position` is where the player is, or None before the tracker wrote it: the vehicle's position when in one, written only when it moves. A snapshot keeps it, so a moving player gets a new snapshot nearly every frame.
- A reconnect brings back the same `Player`, so `is` compares people. Players are keyed by nick, the name without the clan prefix: unique among connected players, and kept when a player comes back under another prefix. `player.prefix` is the prefix, "" without one, and `player.name` the name as written; a snapshot has them too.
- `player.id` is the current slot, or the last one after leaving. Slots are reused by other players, so the id is not an identity. `state.player(id)` resolves a slot in the current frame's messages to whoever holds it now.
- `player.status` says where the soldier is: `prd.Status.UP`, `DOWN` (can be revived), `DEAD` (spawn screen, after a death or before the first spawn) or `DISCONNECTED`. Trust it over `health`: the tracker writes health truncated, so a soldier up below 1 HP reads 0, and -2 for a man down.
- A field the tracker never wrote holds the tracker's own default: 0 for team, squad, health and the score counters, `DEAD` for status.
- `player.vehicle` is the live `Vehicle` the player is in, None on foot, with `seat_number` and `seat_name`. In a snapshot, `vehicle` is a `VehicleSeat`: the vehicle's id and the seat, never the live vehicle. The seat number is a kind, not an index: 0 driver or pilot, 1 a gun, cupola or UAV, 2 any other seat.
- A departed player has no soldier, no vehicle and no squad, which the game does to a leaving player and the tracker doesn't write. Team and score counters stay as last written.

## Vehicles

- `state.vehicles` holds the vehicles in play now; `state.vehicle(id)` finds any vehicle of the round by id, destroyed ones included. The id is the tracker's counter: unique within the round, never reused, and what raw messages refer to.
- The tracker knows a vehicle only once someone has entered it, or a deployable once it is built. A vehicle nobody entered is not in the state, and its loss writes no message.
- A `Vehicle` is updated in place, like a `Player`: `name` (the root template, lowercased), `type` (the game's `VehicleType`, see `docs/api/vehicles.md`), `team`, `health` (as written: -1 a wreck), `occupants` (the `Player`s inside, in order of getting in) and `last_driver` (the last player in seat 0, kept after they get out).
- `vehicle.destroyed` is the vehicle as of its `VehicleDestroyed` message, a frozen `VehicleSnapshot` with who was inside and their seats; None while in play. It is taken at the message because the frame's `PlayerUpdate`, written after it, already has the occupants out. The tracker writes the same message when it removes a vehicle without a destruction: a deployable taken down, or a vehicle that vanished from the engine, as on some despawns. `vehicle.vanished` is True for the latter: the tracker found it gone at its own update and wrote the message after the frame's `PlayerUpdate`, so no game event destroyed it and no ticket was taken.
- `vehicle.snapshot()` gives a `VehicleSnapshot` at any moment: the vehicle's fields, its occupants and last driver as `PlayerSnapshot`s, and `is_wreck`.

## Flags

- `state.flags` holds the round's flags in the order the tracker listed them; `state.flag(id)` finds one by its id, the map's `ControlPointID`. The tracker lists them once, at round start, and writes each neutralize and capture after that. Flags never move.
- A `Flag` is updated in place: `id`, `position`, `radius`, `owner` (0 neutral, else the team holding it) and `last_owner`.
- `last_owner` is the team that held the flag before it last went neutral, kept through the capture that follows; None while it never has. The game takes tickets from it when the other team captures, so a flag neutral at the start costs nothing on its first capture, and a flag won back by its owner costs nothing.
