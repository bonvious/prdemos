# prdemos

Fast parser for Project Reality demo files (.PRdemo).

## Message Types

All messages are typed dataclasses:

- **Combat**: `Kill`, `Revive`, `Chat`
- **Players**: `PlayersAdd`, `PlayersUpdate`, `PlayerRemove`, `KitAllocated`
- **Vehicles**: `VehiclesAdd`, `VehiclesUpdate`, `VehicleDestroyed`
- **Teams**: `FobsAdd`, `FobsRemove`, `RallyAdd`, `RallyRemove`, `SquadName`, `Tickets`
- **Objectives**: `FlagList`, `FlagUpdate`, `CachesAdd`, `CacheRemove`, `IntelChange`
- **Meta**: `ServerDetails`, `Ticks`, `RoundEnd`
