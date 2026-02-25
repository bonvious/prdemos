"""PRdemo message types."""

from dataclasses import dataclass
from typing import NamedTuple


class Position(NamedTuple):
    x: int  # east/west
    y: int  # vertical (altitude)
    z: int  # north/south


class TeamSquad(NamedTuple):
    team: int   # 1 or 2
    squad: int  # squad number within team

    @classmethod
    def from_packed(cls, v: int) -> "TeamSquad":
        return cls(team=2 if v >= 128 else 1, squad=v & 0x7F)


# Combat

@dataclass(slots=True)
class Kill:
    attacker: int
    victim: int
    weapon: str


@dataclass(slots=True)
class Revive:
    medic: int
    patient: int


@dataclass(slots=True)
class Chat:
    channel: int
    player_id: int
    message: str


# Players

@dataclass(slots=True)
class PlayerAdd:
    id: int
    ign: str
    hash: str
    ip: str


@dataclass(slots=True)
class PlayersAdd:
    players: list[PlayerAdd]


@dataclass(slots=True)
class PlayerRemove:
    id: int


@dataclass(slots=True)
class PlayerVehicle:
    id: int
    seat_name: str | None = None
    seat_number: int | None = None


@dataclass(slots=True)
class PlayerUpdate:
    id: int
    team: int | None = None
    squad: int | None = None
    is_squad_leader: bool | None = None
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


@dataclass(slots=True)
class KitAllocated:
    player_id: int
    kit_name: str


# Vehicles

@dataclass(slots=True)
class VehicleAdd:
    id: int
    name: str
    max_health: int


@dataclass(slots=True)
class VehiclesAdd:
    vehicles: list[VehicleAdd]


@dataclass(slots=True)
class VehicleUpdate:
    id: int
    team: int | None = None
    position: Position | None = None
    rotation: int | None = None
    health: int | None = None


@dataclass(slots=True)
class VehiclesUpdate:
    vehicles: list[VehicleUpdate]


@dataclass(slots=True)
class VehicleDestroyed:
    id: int
    is_killer_known: bool
    killer: int


# Teams

@dataclass(slots=True)
class FobAdd:
    id: int
    team: int
    position: Position


@dataclass(slots=True)
class FobsAdd:
    fobs: list[FobAdd]


@dataclass(slots=True)
class FobRemove:
    id: int


@dataclass(slots=True)
class FobsRemove:
    fobs: list[FobRemove]


@dataclass(slots=True)
class RallyAdd:
    team_squad: TeamSquad
    position: Position


@dataclass(slots=True)
class RalliesAdd:
    rallies: list[RallyAdd]


@dataclass(slots=True)
class RallyRemove:
    team_squad: TeamSquad


@dataclass(slots=True)
class SquadName:
    team_squad: TeamSquad
    name: str


@dataclass(slots=True)
class SquadNames:
    names: list[SquadName]


@dataclass(slots=True)
class SLOrder:
    team_squad: TeamSquad
    order_type: int
    position: Position


@dataclass(slots=True)
class SLOrders:
    orders: list[SLOrder]


@dataclass(slots=True)
class Tickets:
    team: int
    tickets: int


# Objectives

@dataclass(slots=True)
class Flag:
    id: int
    owner: int
    position: Position
    radius: int


@dataclass(slots=True)
class FlagList:
    flags: list[Flag]


@dataclass(slots=True)
class FlagUpdate:
    id: int
    new_owner: int


@dataclass(slots=True)
class CacheAdd:
    id: int
    position: Position


@dataclass(slots=True)
class CachesAdd:
    caches: list[CacheAdd]


@dataclass(slots=True)
class CacheRemove:
    id: int


@dataclass(slots=True)
class CacheReveal:
    id: int


@dataclass(slots=True)
class CachesReveal:
    caches: list[CacheReveal]


@dataclass(slots=True)
class IntelChange:
    intel_count: int


@dataclass(slots=True)
class DodPoint:
    x: float
    z: float


@dataclass(slots=True)
class Dod:
    team: int
    inverted: int
    dod_type: int
    num_points: int
    points: list[DodPoint]


@dataclass(slots=True)
class DodList:
    dods: list[Dod]


# Projectiles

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


@dataclass(slots=True)
class ProjUpdate:
    id: int
    rotation: int
    position: Position


@dataclass(slots=True)
class ProjsUpdate:
    projs: list[ProjUpdate]


@dataclass(slots=True)
class ProjRemove:
    id: int


@dataclass(slots=True)
class ProjsRemove:
    projs: list[ProjRemove]


# Meta

@dataclass(slots=True)
class MapInfo:
    name: str
    gamemode: str
    layer: int


@dataclass(slots=True)
class ServerDetails:
    version: int
    demo_time_per_tick: float  # NOT the game tick rate (which is 0.04s, fixed).
    ip_port: str
    server_name: str
    max_players: int
    round_length: int
    briefing_time: int
    map: MapInfo
    blufor_team: str
    opfor_team: str
    start_time: int
    tickets1: int
    tickets2: int
    map_size: float | None


@dataclass(slots=True)
class Ticks:
    ticks: int


@dataclass(slots=True)
class RoundEnd:
    pass


# Unknown message (forward compatibility)

@dataclass(slots=True)
class UnknownMessage:
    type_byte: int
    payload: bytes


# Union of all message types
Message = (
    ServerDetails | DodList |
    PlayersUpdate | PlayersAdd | PlayerRemove |
    VehiclesUpdate | VehiclesAdd | VehicleDestroyed |
    FobsAdd | FobsRemove |
    FlagUpdate | FlagList |
    Kill | Chat | Tickets |
    RalliesAdd | RallyRemove |
    CachesAdd | CacheRemove | CachesReveal | IntelChange |
    ProjsUpdate | ProjsAdd | ProjsRemove |
    Revive | KitAllocated | SquadNames | SLOrders |
    RoundEnd | Ticks |
    UnknownMessage
)
