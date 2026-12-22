"""PRdemo message types.

Ordered by protocol opcode (0x00..0xF1), matching realitytracker convention.
Message classes take the protocol's message names. A message whose body is a
list of entries holds them as `<Message>Record` objects. Single-entry messages
carry the entry's fields directly.
"""

import math
from dataclasses import dataclass
from typing import ClassVar, NamedTuple


class Position(NamedTuple):
    x: int
    """East/west."""
    y: int
    """Vertical (altitude)."""
    z: int
    """North/south."""

    def slant_range(self, to: Position) -> float:
        """Straight distance between positions through the air in bf meters.

        Tracker truncates to whole meters, hence the precision of ~3.5m.
        """
        return math.dist(self, to)

    def ground_range(self, to: Position) -> float:
        """Distance on the map between positions, ignoring altitude, in bf meters.

        Tracker truncates to whole meters, hence the precision of ~2.8m.
        """
        return math.hypot(self.x - to.x, self.z - to.z)


class TeamSquad(NamedTuple):
    team: int
    """1 or 2."""
    squad: int
    """Squad number within team."""


# 0x00 ServerDetails


@dataclass(slots=True)
class MapInfo:
    name: str
    """E.g. "kashan_desert"."""
    gamemode: str
    """E.g. "gpm_cq"."""
    layer: int
    """E.g. 64, 128."""


@dataclass(slots=True)
class ServerDetails:
    """First message in every demo."""

    version: int
    demo_time_per_tick: float
    """Seconds between Ticks (writer's update interval)."""
    ip_port: str
    server_name: str
    max_players: int
    round_length: int
    """Seconds."""
    briefing_time: int
    """Seconds."""
    map: MapInfo
    blufor_team: str
    """Faction name."""
    opfor_team: str
    """Faction name."""
    start_time: int
    """Unix timestamp, uint32."""
    tickets1: int
    """Team 1 (opfor_team) tickets at round start."""
    tickets2: int
    """Team 2 (blufor_team) tickets at round start."""
    map_size: float | None
    """None if the demo omits it."""


# 0x01 DodList


@dataclass(slots=True)
class DodPoint:
    x: float
    z: float


@dataclass(slots=True)
class DodListRecord:
    team: int
    inverted: int
    """Raw byte, written as `not inverted`: 1 = combat area, 0 = DOD."""
    dod_type: int
    """Zone vehicle type 0-9, 4 = all."""
    num_points: int
    points: list[DodPoint]


@dataclass(slots=True)
class DodList:
    dods: list[DodListRecord]


# 0x10 PlayerUpdate


@dataclass(slots=True)
class PlayerVehicle:
    id: int
    """Negative = no vehicle (-1 exited, -1001 never entered)."""
    seat_name: str | None = None
    """Only if id >= 0."""
    seat_number: int | None = None
    """Only if id >= 0."""


@dataclass(slots=True)
class PlayerUpdateRecord:
    """Only `id` is always set.

    Other fields are None unless they changed in this update.
    """

    id: int
    team: int | None = None
    """1 or 2."""
    squad: int | None = None
    """0 = unassigned/commander, 1-9 = squad."""
    is_squad_leader: bool | None = None
    """True = squad leader (or commander if squad=0)."""
    vehicle: PlayerVehicle | None = None
    health: int | None = None
    score: int | None = None
    teamwork_score: int | None = None
    kills: int | None = None
    deaths: int | None = None
    ping: int | None = None
    is_alive: bool | None = None
    is_joining: bool | None = None
    position: Position | None = None
    rotation: int | None = None
    kit_name: str | None = None


@dataclass(slots=True)
class PlayerUpdate:
    players: list[PlayerUpdateRecord]


# 0x11 PlayerAdd


@dataclass(slots=True)
class PlayerAddRecord:
    id: int
    ign: str
    """In-game name."""
    hash: str
    """Player hash."""
    ip: str
    """IP address."""


@dataclass(slots=True)
class PlayerAdd:
    players: list[PlayerAddRecord]


# 0x12 PlayerRemove


@dataclass(slots=True)
class PlayerRemove:
    id: int


# 0x20 VehicleUpdate


@dataclass(slots=True)
class VehicleUpdateRecord:
    """Only `id` is always set.

    Other fields are None unless they changed in this update.
    """

    id: int
    team: int | None = None
    position: Position | None = None
    rotation: int | None = None
    health: int | None = None


@dataclass(slots=True)
class VehicleUpdate:
    vehicles: list[VehicleUpdateRecord]


# 0x21 VehicleAdd


@dataclass(slots=True)
class VehicleAdd:
    id: int
    name: str
    """Vehicle template name."""
    max_health: int


# 0x22 VehicleDestroyed


@dataclass(slots=True)
class VehicleDestroyed:
    id: int
    is_killer_known: bool
    killer: int
    """Player id, only valid if is_killer_known."""


# 0x30 FobAdd


@dataclass(slots=True)
class FobAdd:
    id: int
    team: int
    position: Position


# 0x31 FobRemove


@dataclass(slots=True)
class FobRemove:
    id: int


# 0x40 FlagUpdate


@dataclass(slots=True)
class FlagUpdate:
    id: int
    new_owner: int


# 0x41 FlagList


@dataclass(slots=True)
class FlagListRecord:
    id: int
    owner: int
    """Team that owns the flag."""
    position: Position
    radius: int


@dataclass(slots=True)
class FlagList:
    flags: list[FlagListRecord]


# 0x50 Kill


@dataclass(slots=True)
class Kill:
    """Actually a down, not necessarily a dead-dead finish."""

    attacker: int
    """Player id."""
    victim: int
    """Player id."""
    weapon: str
    """Weapon template name."""


# 0x51 Chat


@dataclass(slots=True)
class Chat:
    channel: int
    """Chat channel."""
    player_id: int
    message: str


# 0x52 TicketsTeam1, 0x53 TicketsTeam2


@dataclass(slots=True)
class Tickets:
    """Base of TicketsTeam1 and TicketsTeam2, for matching both at once.

    Never yielded by the parser.
    """

    team: ClassVar[int]
    """1 or 2, set by the subclass, not stored on instances."""
    tickets: int
    """Current ticket count of that team."""


@dataclass(slots=True)
class TicketsTeam1(Tickets):
    team: ClassVar[int] = 1


@dataclass(slots=True)
class TicketsTeam2(Tickets):
    team: ClassVar[int] = 2


# 0x60 RallyAdd


@dataclass(slots=True)
class RallyAdd:
    team_squad: TeamSquad
    position: Position


# 0x61 RallyRemove


@dataclass(slots=True)
class RallyRemove:
    team_squad: TeamSquad


# 0x70 CacheAdd


@dataclass(slots=True)
class CacheAddRecord:
    id: int
    position: Position


@dataclass(slots=True)
class CacheAdd:
    caches: list[CacheAddRecord]


# 0x71 CacheRemove


@dataclass(slots=True)
class CacheRemove:
    id: int


# 0x72 CacheReveal


@dataclass(slots=True)
class CacheRevealRecord:
    id: int


@dataclass(slots=True)
class CacheReveal:
    caches: list[CacheRevealRecord]


# 0x73 IntelChange


@dataclass(slots=True)
class IntelChange:
    intel_count: int
    """Can be negative."""


# 0x90 ProjectileUpdate


@dataclass(slots=True)
class ProjectileUpdateRecord:
    id: int
    rotation: int
    position: Position


@dataclass(slots=True)
class ProjectileUpdate:
    projectiles: list[ProjectileUpdateRecord]


# 0x91 ProjectileAdd


@dataclass(slots=True)
class ProjectileAdd:
    id: int
    player_id: int
    type: int
    template_name: str
    rotation: int
    position: Position


# 0x92 ProjectileRemove


@dataclass(slots=True)
class ProjectileRemove:
    id: int


# 0xA0 Revive


@dataclass(slots=True)
class Revive:
    medic: int
    """Player id."""
    patient: int
    """Player id."""


# 0xA1 KitAllocated


@dataclass(slots=True)
class KitAllocated:
    player_id: int
    kit_name: str


# 0xA2 SquadName


@dataclass(slots=True)
class SquadName:
    team_squad: TeamSquad
    name: str


# 0xA3 SLOrders


@dataclass(slots=True)
class SLOrdersRecord:
    team_squad: TeamSquad
    order_type: int
    """-1 = no order."""
    position: Position


@dataclass(slots=True)
class SLOrders:
    orders: list[SLOrdersRecord]


# 0xF0 RoundEnd


@dataclass(slots=True)
class RoundEnd:
    """Empty message signaling round end."""


# 0xF1 Ticks

TICKS_UNIT_SECONDS = 0.04  # length of one `Ticks.ticks` unit (realitytracker.py:128)


@dataclass(slots=True)
class Ticks:
    """Closes a frame: the messages since the previous Ticks are one frame.

    The tracker writes one per update, every `ServerDetails.demo_time_per_tick` seconds,
    0.3 by default. `GameState.frame` counts them and `GameState.time` sums `ticks`.
    """

    ticks: int
    """Game time since the previous Ticks, in 0.04 s units: 7 to 9 at the default
    interval.
    """


# Unknown message (forward compatibility)


@dataclass(slots=True)
class UnknownMessage:
    type_byte: int
    """The type byte the parser has no parser for."""
    payload: bytes
    """Raw message bytes after the type byte."""


# Union of all message types
Message = (
    ServerDetails
    | DodList
    | PlayerUpdate
    | PlayerAdd
    | PlayerRemove
    | VehicleUpdate
    | VehicleAdd
    | VehicleDestroyed
    | FobAdd
    | FobRemove
    | FlagUpdate
    | FlagList
    | Kill
    | Chat
    | TicketsTeam1
    | TicketsTeam2
    | RallyAdd
    | RallyRemove
    | CacheAdd
    | CacheRemove
    | CacheReveal
    | IntelChange
    | ProjectileUpdate
    | ProjectileAdd
    | ProjectileRemove
    | Revive
    | KitAllocated
    | SquadName
    | SLOrders
    | RoundEnd
    | Ticks
    | UnknownMessage
)
