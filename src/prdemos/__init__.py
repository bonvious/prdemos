"""PRdemos - Project Reality demo file parser and analyzer."""

from prdemos import messages
from prdemos.reader import read
from prdemos.game_state import GameState, GameTick, Player, GameInfo
from prdemos.parser import parse
from prdemos.vehicles import get_ticket_cost

# Core API
__all__ = [
    # Entry points
    "parse",
    "read",
    "GameState",
    # Game state types
    "GameTick",
    "GameInfo",
    "Player",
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
    # Combat
    Kill, Revive, Chat,
    # Players
    PlayerAdd, PlayersAdd, PlayerRemove,
    PlayerUpdate, PlayersUpdate, PlayerVehicle, KitAllocated,
    # Vehicles
    VehicleAdd, VehiclesAdd, VehicleUpdate, VehiclesUpdate, VehicleDestroyed,
    # Teams
    FobAdd, FobsAdd, FobRemove, FobsRemove,
    RallyAdd, RalliesAdd, RallyRemove, SquadName, SquadNames, SLOrder, SLOrders, Tickets, TeamSquad,
    # Objectives
    Flag, FlagList, FlagUpdate,
    CacheAdd, CachesAdd, CacheRemove, CacheReveal, CachesReveal,
    IntelChange, DodPoint, Dod, DodList,
    # Projectiles
    ProjAdd, ProjsAdd, ProjUpdate, ProjsUpdate, ProjRemove, ProjsRemove,
    # Meta
    ServerDetails, MapInfo, Ticks, RoundEnd,
    # Other
    UnknownMessage,
)
