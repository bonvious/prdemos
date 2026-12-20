"""Typed parser for Project Reality demo files (`.PRdemo`).

A Project Reality server records each round to a `.PRdemo` file: the PR tracker's stream
of game events and state changes, zlib-compressed. `read(path)` yields it as one typed
message per event, in the order the server wrote them. `GameState` and `tickets` build
on that stream, and anything they don't cover can be read from the messages.

How the stream flows:

- `ServerDetails` comes first: the server, the map and layer, the factions, the round
  length and the starting tickets.
- The rest is frames, each closed by a `Ticks` message: everything between two `Ticks`
  is one tracker update.
- Within a frame, events such as `Kill`, `FobAdd` or `Tickets` come first, as the game
  fires them. `PlayerUpdate` and `VehicleUpdate` come last, with what changed since the
  previous frame.
- Updates are diffs: a field is written only when it changes, so a player's state is the
  sum of every update so far. `GameState` keeps that sum.
- `RoundEnd` closes a finished round. A demo without it is a round the server didn't
  finish.

What the tracker never writes: a wounded soldier dying (only a ticket and a health
change show it), who built a FOB, spawns, a rally already standing when the demo starts,
and a vehicle nobody entered.

Message types by type byte, with the entry class of a message that holds a list:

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
"""

from prdemos import tickets
from prdemos._factions import Faction, faction_name
from prdemos._flag_table import ConfigFlag
from prdemos._game_state import (
    Flag,
    Fob,
    GameState,
    Player,
    PlayerSnapshot,
    Rally,
    Status,
    Vehicle,
    VehicleSeat,
    VehicleSnapshot,
)
from prdemos._grid import GridRef, MapGrid
from prdemos._messages import (
    CacheAdd,
    CacheAddRecord,
    CacheRemove,
    CacheReveal,
    CacheRevealRecord,
    Chat,
    DodList,
    DodListRecord,
    DodPoint,
    FlagList,
    FlagListRecord,
    FlagUpdate,
    FobAdd,
    FobRemove,
    IntelChange,
    Kill,
    KitAllocated,
    MapInfo,
    Message,
    PlayerAdd,
    PlayerAddRecord,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    PlayerVehicle,
    Position,
    ProjectileAdd,
    ProjectileRemove,
    ProjectileUpdate,
    ProjectileUpdateRecord,
    RallyAdd,
    RallyRemove,
    Revive,
    RoundEnd,
    ServerDetails,
    SLOrders,
    SLOrdersRecord,
    SquadName,
    TeamSquad,
    Tickets,
    TicketsTeam1,
    TicketsTeam2,
    Ticks,
    UnknownMessage,
    VehicleAdd,
    VehicleDestroyed,
    VehicleUpdate,
    VehicleUpdateRecord,
)
from prdemos._parser import DemoError, parse
from prdemos._reader import read
from prdemos._vehicles import VehicleType, ticket_cost, vehicle_type

__all__ = [
    "CacheAdd",
    "CacheAddRecord",
    "CacheRemove",
    "CacheReveal",
    "CacheRevealRecord",
    "Chat",
    "ConfigFlag",
    "DemoError",
    "DodList",
    "DodListRecord",
    "DodPoint",
    "Faction",
    "Flag",
    "FlagList",
    "FlagListRecord",
    "FlagUpdate",
    "Fob",
    "FobAdd",
    "FobRemove",
    "GameState",
    "GridRef",
    "IntelChange",
    "Kill",
    "KitAllocated",
    "MapGrid",
    "MapInfo",
    "Message",
    "Player",
    "PlayerAdd",
    "PlayerAddRecord",
    "PlayerRemove",
    "PlayerSnapshot",
    "PlayerUpdate",
    "PlayerUpdateRecord",
    "PlayerVehicle",
    "Position",
    "ProjectileAdd",
    "ProjectileRemove",
    "ProjectileUpdate",
    "ProjectileUpdateRecord",
    "Rally",
    "RallyAdd",
    "RallyRemove",
    "Revive",
    "RoundEnd",
    "SLOrders",
    "SLOrdersRecord",
    "ServerDetails",
    "SquadName",
    "Status",
    "TeamSquad",
    "Tickets",
    "TicketsTeam1",
    "TicketsTeam2",
    "Ticks",
    "UnknownMessage",
    "Vehicle",
    "VehicleAdd",
    "VehicleDestroyed",
    "VehicleSeat",
    "VehicleSnapshot",
    "VehicleType",
    "VehicleUpdate",
    "VehicleUpdateRecord",
    "faction_name",
    "parse",
    "read",
    "ticket_cost",
    "tickets",
    "vehicle_type",
]
