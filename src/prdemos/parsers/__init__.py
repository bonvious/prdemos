"""PRdemo binary parsers."""

from .buffer import Buffer, Position
from .base import parse, parse_messages, MSG_PARSERS, Message

# Combat
from .combat import Kill, Revive, Chat

# Players
from .players import (
    PlayerAdd, PlayersAdd,
    PlayerRemove,
    PlayerUpdate, PlayersUpdate, PlayerVehicle,
    KitAllocated,
)

# Vehicles
from .vehicles import (
    VehicleAdd, VehiclesAdd,
    VehicleUpdate, VehiclesUpdate,
    VehicleDestroyed,
)

# Teams
from .teams import (
    FobAdd, FobsAdd,
    FobRemove, FobsRemove,
    RallyAdd, RallyRemove,
    SquadName,
    SLOrder, SLOrders,
    Tickets,
)

# Objectives
from .objectives import (
    Flag, FlagList, FlagUpdate,
    CacheAdd, CachesAdd,
    CacheRemove,
    CacheReveal, CachesReveal,
    IntelChange,
    DodPoint, DodList,
)

# Projectiles
from .projectiles import (
    ProjAdd, ProjsAdd,
    ProjUpdate, ProjsUpdate,
    ProjRemove, ProjsRemove,
)

# Meta
from .meta import ServerDetails, MapInfo, Ticks, RoundEnd

__all__ = [
    # Core
    "Buffer", "Position", "parse", "parse_messages", "MSG_PARSERS", "Message",
    # Combat
    "Kill", "Revive", "Chat",
    # Players
    "PlayerAdd", "PlayersAdd", "PlayerRemove",
    "PlayerUpdate", "PlayersUpdate", "PlayerVehicle", "KitAllocated",
    # Vehicles
    "VehicleAdd", "VehiclesAdd", "VehicleUpdate", "VehiclesUpdate", "VehicleDestroyed",
    # Teams
    "FobAdd", "FobsAdd", "FobRemove", "FobsRemove",
    "RallyAdd", "RallyRemove", "SquadName", "SLOrder", "SLOrders", "Tickets",
    # Objectives
    "Flag", "FlagList", "FlagUpdate",
    "CacheAdd", "CachesAdd", "CacheRemove", "CacheReveal", "CachesReveal",
    "IntelChange", "DodPoint", "DodList",
    # Projectiles
    "ProjAdd", "ProjsAdd", "ProjUpdate", "ProjsUpdate", "ProjRemove", "ProjsRemove",
    # Meta
    "ServerDetails", "MapInfo", "Ticks", "RoundEnd",
]
