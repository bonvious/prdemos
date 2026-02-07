# Message Types

All messages are dataclasses. Fields marked with `| None` are optional (only present when that data changed).

## Common Types

### Position
```python
class Position(NamedTuple):
    x: int  # east/west
    y: int  # vertical (altitude)
    z: int  # north/south
```

## Combat

### Kill
```python
attacker: int   # player id
victim: int     # player id
weapon: str     # weapon template name
```
Doesn't mean victim is dead-dead.

### Revive
```python
medic: int      # player id
patient: int    # player id
```

### Chat
```python
channel: int    # chat channel
player_id: int
message: str
```

## Players

### PlayersAdd
```python
players: list[PlayerAdd]
```

### PlayerAdd
```python
id: int
ign: str        # in-game name
hash: str       # player hash
ip: str         # IP address
```

### PlayerRemove
```python
id: int
```

### PlayersUpdate
```python
players: list[PlayerUpdate]
```

### PlayerUpdate
```python
id: int
team: int | None              # 1 or 2
squad: int | None             # 0 = unassigned/commander, 1-9 = squad
is_squad_leader: bool | None  # True = squad leader (or commander if squad=0)
vehicle: PlayerVehicle | None
health: int | None
score: int | None
teamwork_score: int | None
kills: int | None
teamkills: int | None
deaths: int | None
ping: int | None
is_alive: bool | None
is_joining: bool | None
position: Position | None
rotation: int | None
kit_name: str | None
```

### PlayerVehicle
```python
id: int                       # vehicle id, -1 = exited vehicle
seat_name: str | None         # only if id >= 0
seat_number: int | None       # only if id >= 0
```

### KitAllocated
```python
player_id: int
kit_name: str
```

## Vehicles

### VehiclesAdd
```python
vehicles: list[VehicleAdd]
```

### VehicleAdd
```python
id: int
name: str           # vehicle template name
max_health: int
```

### VehiclesUpdate
```python
vehicles: list[VehicleUpdate]
```

### VehicleUpdate
```python
id: int
team: int | None
position: Position | None
rotation: int | None
health: int | None
```

### VehicleDestroyed
```python
id: int
is_killer_known: bool
killer: int             # player id (only valid if is_killer_known)
```

## Teams

### FobsAdd
```python
fobs: list[FobAdd]
```

### FobAdd
```python
id: int
team: int
position: Position
```

### FobsRemove
```python
fobs: list[FobRemove]
```

### FobRemove
```python
id: int
```

### RallyAdd
```python
team: int
squad: int
position: Position
```

### RallyRemove
```python
team: int
squad: int
```

### SquadName
```python
team: int
squad: int
name: str
```

### SLOrders
```python
orders: list[SLOrder]
```

### SLOrder
```python
team: int
squad: int
order_type: int
position: Position
```

### Tickets
```python
tickets: int    # current ticket count (for one team)
```

## Objectives

### FlagList
```python
flags: list[Flag]
```

### Flag
```python
id: int
owner: int          # team that owns the flag
position: Position
radius: int
```

### FlagUpdate
```python
id: int
new_owner: int
```

### CachesAdd
```python
caches: list[CacheAdd]
```

### CacheAdd
```python
id: int
position: Position
```

### CacheRemove
```python
id: int
```

### CachesReveal
```python
caches: list[CacheReveal]
```

### CacheReveal
```python
id: int
```

### IntelChange
```python
intel_count: int    # can be negative
```

### DodList
```python
team: int
inverted: int
dod_type: int
num_points: int
points: list[DodPoint]
```

### DodPoint
```python
x: float
z: float
```

## Projectiles

### ProjsAdd
```python
projs: list[ProjAdd]
```

### ProjAdd
```python
id: int
player_id: int
type: int
template_name: str
rotation: int
position: Position
```

### ProjsUpdate
```python
projs: list[ProjUpdate]
```

### ProjUpdate
```python
id: int
rotation: int
position: Position
```

### ProjsRemove
```python
projs: list[ProjRemove]
```

### ProjRemove
```python
id: int
```

## Meta

### ServerDetails
First message in every demo.

```python
version: int
demo_time_per_tick: float
ip_port: str
server_name: str
max_players: int
round_length: int       # seconds
briefing_time: int      # seconds
map: MapInfo
blufor_team: str        # faction name
opfor_team: str         # faction name
start_time: int         # unix timestamp
tickets1: int           # blufor starting tickets
tickets2: int           # opfor starting tickets
```

### MapInfo
```python
name: str       # e.g. "kashan_desert"
gamemode: str   # e.g. "gpm_cq"
layer: int      # e.g. 64, 128
```

### Ticks
```python
ticks: int      # number of ticks elapsed
```

### RoundEnd
Empty message signaling round end.
