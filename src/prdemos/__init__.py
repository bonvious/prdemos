"""PRdemos - Project Reality demo file parser and analyzer."""

from prdemos.reader import read
from prdemos.game_state import GameState, GameTick, Player, GameInfo
from prdemos.parser import parse, Buffer
from prdemos.messages import (
    # Core
    Message, Position,
    # Combat
    Kill, Revive, Chat,
    # Players
    PlayerAdd, PlayersAdd, PlayerRemove,
    PlayerUpdate, PlayersUpdate, PlayerVehicle, KitAllocated,
    # Vehicles
    VehicleAdd, VehiclesAdd, VehicleUpdate, VehiclesUpdate, VehicleDestroyed,
    # Teams
    FobAdd, FobsAdd, FobRemove, FobsRemove,
    RallyAdd, RallyRemove, SquadName, SLOrder, SLOrders, Tickets,
    # Objectives
    Flag, FlagList, FlagUpdate,
    CacheAdd, CachesAdd, CacheRemove, CacheReveal, CachesReveal,
    IntelChange, DodPoint, DodList,
    # Projectiles
    ProjAdd, ProjsAdd, ProjUpdate, ProjsUpdate, ProjRemove, ProjsRemove,
    # Meta
    ServerDetails, MapInfo, Ticks, RoundEnd,
    # Other
    UnknownMessage,
)
