# messages

All messages are dataclasses in the `prdemos` namespace, named after the protocol's message types, in type byte order:

| Type | Message | Entry |
|---|---|---|
| `0x00` | `ServerDetails` | - |
| `0x01` | `DodList` | `DodListRecord` |
| `0x10` | `PlayerUpdate` | `PlayerUpdateRecord` |
| `0x11` | `PlayerAdd` | `PlayerAddRecord` |
| `0x12` | `PlayerRemove` | - |
| `0x20` | `VehicleUpdate` | `VehicleUpdateRecord` |
| `0x21` | `VehicleAdd` | - |
| `0x22` | `VehicleDestroyed` | - |
| `0x30` | `FobAdd` | - |
| `0x31` | `FobRemove` | - |
| `0x40` | `FlagUpdate` | - |
| `0x41` | `FlagList` | `FlagListRecord` |
| `0x50` | `Kill` | - |
| `0x51` | `Chat` | - |
| `0x52` | `TicketsTeam1` | - |
| `0x53` | `TicketsTeam2` | - |
| `0x60` | `RallyAdd` | - |
| `0x61` | `RallyRemove` | - |
| `0x70` | `CacheAdd` | `CacheAddRecord` |
| `0x71` | `CacheRemove` | - |
| `0x72` | `CacheReveal` | `CacheRevealRecord` |
| `0x73` | `IntelChange` | - |
| `0x90` | `ProjectileUpdate` | `ProjectileUpdateRecord` |
| `0x91` | `ProjectileAdd` | - |
| `0x92` | `ProjectileRemove` | - |
| `0xA0` | `Revive` | - |
| `0xA1` | `KitAllocated` | - |
| `0xA2` | `SquadName` | - |
| `0xA3` | `SLOrders` | `SLOrdersRecord` |
| `0xF0` | `RoundEnd` | - |
| `0xF1` | `Ticks` | - |

Fields of every type, with notes on units and meaning, are in `src/prdemos/_messages.py`.

## Shapes

A message whose body is a list of entries holds them in a list of `<Message>Record` objects, for example `PlayerUpdate(players=[PlayerUpdateRecord(...), ...])`. `VehicleAdd`, `FobAdd`, `FobRemove`, `RallyAdd`, `SquadName`, `ProjectileAdd` and `ProjectileRemove` always hold one entry in demo files, so their fields sit directly on the message: `RallyAdd(team_squad=..., position=...)`.

`TicketsTeam1` and `TicketsTeam2` share the base `Tickets`, which has a `team` class constant. `case prd.Tickets(team=t, tickets=n):` matches both. `Tickets` is for matching only: the parser never yields it.

A message type the parser doesn't know comes through as `UnknownMessage` with its raw payload, so newer demo files still parse.

## Time

Game time comes from `Ticks` messages: each one advances the clock by its `ticks` value in 0.04 s units, and every message read before the next `Ticks` belongs to the same frame. `prd.GameState` keeps this clock for you (`game-state.md`).

## Matching pitfall

`case Kill:` without parentheses matches every message and binds it to a variable named `Kill`. A class pattern needs the parentheses: `case prd.Kill():`.
