"""PRdemo message types.

Ordered by protocol opcode (0x00..0xF1), matching realitytracker convention.
"""

from dataclasses import dataclass
from typing import NamedTuple


class Position(NamedTuple):
    x: int  # east/west
    y: int  # vertical (altitude)
    z: int  # north/south


class TeamSquad(NamedTuple):
    team: int  # 1 or 2
    squad: int  # squad number within team

    @classmethod
    def from_packed(cls, v: int) -> TeamSquad:
        """Decode the demo's packed team and squad byte.

        128 and up is team 2, the low 7 bits are the squad.
        """
        return cls(team=2 if v >= 128 else 1, squad=v & 0x7F)


# 0x00 ServerDetails


@dataclass(slots=True)
class MapInfo:
    name: str  # e.g. "kashan_desert"
    gamemode: str  # e.g. "gpm_cq"
    layer: int  # e.g. 64, 128


@dataclass(slots=True)
class ServerDetails:
    """First message in every demo."""

    version: int
    demo_time_per_tick: float  # seconds between Ticks (writer's update interval)
    ip_port: str
    server_name: str
    max_players: int
    round_length: int  # seconds
    briefing_time: int  # seconds
    map: MapInfo
    blufor_team: str  # faction name
    opfor_team: str  # faction name
    start_time: int  # unix timestamp, uint32
    tickets1: int  # team 1 (opfor_team) tickets at round start
    tickets2: int  # team 2 (blufor_team) tickets at round start
    map_size: float | None  # None if the demo omits it


# 0x01 DodList


@dataclass(slots=True)
class DodPoint:
    x: float
    z: float


@dataclass(slots=True)
class Dod:
    team: int
    inverted: int  # raw byte, written as `not inverted`: 1 = combat area, 0 = DOD
    dod_type: int  # zone vehicle type 0-9, 4 = all
    num_points: int
    points: list[DodPoint]


@dataclass(slots=True)
class DodList:
    dods: list[Dod]


# 0x10 PlayerUpdate


@dataclass(slots=True)
class PlayerVehicle:
    id: int  # negative = no vehicle (-1 exited, -1001 never entered)
    seat_name: str | None = None  # only if id >= 0
    seat_number: int | None = None  # only if id >= 0


@dataclass(slots=True)
class PlayerUpdate:
    """Only `id` is always set.

    Other fields are None unless they changed in this update.
    """

    id: int
    team: int | None = None  # 1 or 2
    squad: int | None = None  # 0 = unassigned/commander, 1-9 = squad
    is_squad_leader: bool | None = None  # True = squad leader (or commander if squad=0)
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
class PlayersUpdate:
    players: list[PlayerUpdate]


# 0x11 PlayerAdd


@dataclass(slots=True)
class PlayerAdd:
    id: int
    ign: str  # in-game name
    hash: str  # player hash
    ip: str  # IP address


@dataclass(slots=True)
class PlayersAdd:
    players: list[PlayerAdd]


# 0x12 PlayerRemove


@dataclass(slots=True)
class PlayerRemove:
    id: int


# 0x20 VehicleUpdate


@dataclass(slots=True)
class VehicleUpdate:
    """Only `id` is always set.

    Other fields are None unless they changed in this update.
    """

    id: int
    team: int | None = None
    position: Position | None = None
    rotation: int | None = None
    health: int | None = None


@dataclass(slots=True)
class VehiclesUpdate:
    vehicles: list[VehicleUpdate]


# 0x21 VehicleAdd


@dataclass(slots=True)
class VehicleAdd:
    id: int
    name: str  # vehicle template name
    max_health: int


@dataclass(slots=True)
class VehiclesAdd:
    vehicles: list[VehicleAdd]


# 0x22 VehicleDestroyed


@dataclass(slots=True)
class VehicleDestroyed:
    id: int
    is_killer_known: bool
    killer: int  # player id, only valid if is_killer_known


# 0x30 FobAdd


@dataclass(slots=True)
class FobAdd:
    id: int
    team: int
    position: Position


@dataclass(slots=True)
class FobsAdd:
    fobs: list[FobAdd]


# 0x31 FobRemove


@dataclass(slots=True)
class FobRemove:
    id: int


@dataclass(slots=True)
class FobsRemove:
    fobs: list[FobRemove]


# 0x40 FlagUpdate


@dataclass(slots=True)
class FlagUpdate:
    id: int
    new_owner: int


# 0x41 FlagList


@dataclass(slots=True)
class Flag:
    id: int
    owner: int  # team that owns the flag
    position: Position
    radius: int


@dataclass(slots=True)
class FlagList:
    flags: list[Flag]


# 0x50 Kill


@dataclass(slots=True)
class Kill:
    """Actually a down, not necessarily a dead-dead finish."""

    attacker: int  # player id
    victim: int  # player id
    weapon: str  # weapon template name


# 0x51 Chat


@dataclass(slots=True)
class Chat:
    channel: int  # chat channel
    player_id: int
    message: str


# 0x52/0x53 Tickets


@dataclass(slots=True)
class Tickets:
    team: int  # 1 or 2 (type byte 0x52 is team 1, 0x53 is team 2)
    tickets: int  # current ticket count of that team


# 0x60 RallyAdd


@dataclass(slots=True)
class RallyAdd:
    team_squad: TeamSquad
    position: Position


@dataclass(slots=True)
class RalliesAdd:
    rallies: list[RallyAdd]


# 0x61 RallyRemove


@dataclass(slots=True)
class RallyRemove:
    team_squad: TeamSquad


# 0x70 CacheAdd


@dataclass(slots=True)
class CacheAdd:
    id: int
    position: Position


@dataclass(slots=True)
class CachesAdd:
    caches: list[CacheAdd]


# 0x71 CacheRemove


@dataclass(slots=True)
class CacheRemove:
    id: int


# 0x72 CacheReveal


@dataclass(slots=True)
class CacheReveal:
    id: int


@dataclass(slots=True)
class CachesReveal:
    caches: list[CacheReveal]


# 0x73 IntelChange


@dataclass(slots=True)
class IntelChange:
    intel_count: int  # can be negative


# 0x90 ProjUpdate


@dataclass(slots=True)
class ProjUpdate:
    id: int
    rotation: int
    position: Position


@dataclass(slots=True)
class ProjsUpdate:
    projs: list[ProjUpdate]


# 0x91 ProjAdd


@dataclass(slots=True)
class ProjAdd:
    id: int
    player_id: int
    type: int
    template_name: str
    rotation: int
    position: Position


@dataclass(slots=True)
class ProjsAdd:
    projs: list[ProjAdd]


# 0x92 ProjRemove


@dataclass(slots=True)
class ProjRemove:
    id: int


@dataclass(slots=True)
class ProjsRemove:
    projs: list[ProjRemove]


# 0xA0 Revive


@dataclass(slots=True)
class Revive:
    medic: int  # player id
    patient: int  # player id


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


@dataclass(slots=True)
class SquadNames:
    names: list[SquadName]


# 0xA3 SLOrders


@dataclass(slots=True)
class SLOrder:
    team_squad: TeamSquad
    order_type: int  # -1 = no order
    position: Position


@dataclass(slots=True)
class SLOrders:
    orders: list[SLOrder]


# 0xF0 RoundEnd


@dataclass(slots=True)
class RoundEnd:
    """Empty message signaling round end."""


# 0xF1 Ticks


@dataclass(slots=True)
class Ticks:
    """Advances the clock.

    Every message after it and before the next Ticks belongs to the new tick.
    """

    ticks: int  # game time since the previous Ticks, in 0.04 s units


# Unknown message (forward compatibility)


@dataclass(slots=True)
class UnknownMessage:
    type_byte: int  # the type byte the parser has no parser for
    payload: bytes  # raw message bytes after the type byte


# Union of all message types
Message = (
    ServerDetails
    | DodList
    | PlayersUpdate
    | PlayersAdd
    | PlayerRemove
    | VehiclesUpdate
    | VehiclesAdd
    | VehicleDestroyed
    | FobsAdd
    | FobsRemove
    | FlagUpdate
    | FlagList
    | Kill
    | Chat
    | Tickets
    | RalliesAdd
    | RallyRemove
    | CachesAdd
    | CacheRemove
    | CachesReveal
    | IntelChange
    | ProjsUpdate
    | ProjsAdd
    | ProjsRemove
    | Revive
    | KitAllocated
    | SquadNames
    | SLOrders
    | RoundEnd
    | Ticks
    | UnknownMessage
)
