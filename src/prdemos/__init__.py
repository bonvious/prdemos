"""PRdemos - Project Reality demo file parser and analyzer."""

from prdemos import messages
from prdemos.reader import read
from prdemos.parser import parse
from prdemos.vehicles import get_ticket_cost

# Core API
__all__ = [
    # Entry points
    "parse",
    "read",
    # Message types module
    "messages",
    # Common types (convenience)
    "Message",
    "Position",
    # Vehicles
    "get_ticket_cost",
]

# Re-export common types for convenience
from prdemos.messages import Message, Position

# Flat message imports for convenience (all also available via messages.Kill etc)
from prdemos.messages import (
    # 0x00
    ServerDetails,
    MapInfo,
    # 0x01
    DodPoint,
    Dod,
    DodList,
    # 0x10
    PlayerUpdate,
    PlayersUpdate,
    PlayerVehicle,
    # 0x11
    PlayerAdd,
    PlayersAdd,
    # 0x12
    PlayerRemove,
    # 0x20
    VehicleUpdate,
    VehiclesUpdate,
    # 0x21
    VehicleAdd,
    VehiclesAdd,
    # 0x22
    VehicleDestroyed,
    # 0x30
    FobAdd,
    FobsAdd,
    # 0x31
    FobRemove,
    FobsRemove,
    # 0x40
    FlagUpdate,
    # 0x41
    Flag,
    FlagList,
    # 0x50
    Kill,
    # 0x51
    Chat,
    # 0x52/0x53
    Tickets,
    # 0x60
    RallyAdd,
    RalliesAdd,
    # 0x61
    RallyRemove,
    # 0x70
    CacheAdd,
    CachesAdd,
    # 0x71
    CacheRemove,
    # 0x72
    CacheReveal,
    CachesReveal,
    # 0x73
    IntelChange,
    # 0x90
    ProjUpdate,
    ProjsUpdate,
    # 0x91
    ProjAdd,
    ProjsAdd,
    # 0x92
    ProjRemove,
    ProjsRemove,
    # 0xA0
    Revive,
    # 0xA1
    KitAllocated,
    # 0xA2
    SquadName,
    SquadNames,
    TeamSquad,
    # 0xA3
    SLOrder,
    SLOrders,
    # 0xF0
    RoundEnd,
    # 0xF1
    Ticks,
    # Other
    UnknownMessage,
)
