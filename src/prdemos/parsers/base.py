"""Core parsing logic and message dispatch."""

from typing import Iterator

from .buffer import Buffer
from .combat import Kill, Revive, Chat, parse_kill, parse_revive, parse_chat
from .players import (
    PlayersAdd, PlayerRemove, PlayersUpdate, KitAllocated,
    parse_player_add, parse_player_remove, parse_player_update, parse_kit_allocated,
)
from .vehicles import (
    VehiclesAdd, VehiclesUpdate, VehicleDestroyed,
    parse_vehicle_add, parse_vehicle_update, parse_vehicle_destroyed,
)
from .teams import (
    FobsAdd, FobsRemove, RallyAdd, RallyRemove, SquadName, SLOrders, Tickets,
    parse_fob_add, parse_fob_remove, parse_rally_add, parse_rally_remove,
    parse_squad_name, parse_sl_orders, parse_tickets,
)
from .objectives import (
    FlagList, FlagUpdate, CachesAdd, CacheRemove, CachesReveal, IntelChange, DodList,
    parse_flag_list, parse_flag_update, parse_cache_add, parse_cache_remove,
    parse_cache_reveal, parse_intel_change, parse_dod_list,
)
from .projectiles import (
    ProjsAdd, ProjsUpdate, ProjsRemove,
    parse_proj_add, parse_proj_update, parse_proj_remove,
)
from .meta import (
    ServerDetails, Ticks, RoundEnd,
    parse_server_details, parse_ticks, parse_roundend,
)

# All message types that can be yielded
Message = (
    ServerDetails | DodList |
    PlayersUpdate | PlayersAdd | PlayerRemove |
    VehiclesUpdate | VehiclesAdd | VehicleDestroyed |
    FobsAdd | FobsRemove |
    FlagUpdate | FlagList |
    Kill | Chat | Tickets |
    RallyAdd | RallyRemove |
    CachesAdd | CacheRemove | CachesReveal | IntelChange |
    ProjsUpdate | ProjsAdd | ProjsRemove |
    Revive | KitAllocated | SquadName | SLOrders |
    RoundEnd | Ticks
)

# Message type dispatch table: type_byte -> parser_func
MSG_PARSERS = {
    0x00: parse_server_details,
    0x01: parse_dod_list,
    0x10: parse_player_update,
    0x11: parse_player_add,
    0x12: parse_player_remove,
    0x20: parse_vehicle_update,
    0x21: parse_vehicle_add,
    0x22: parse_vehicle_destroyed,
    0x30: parse_fob_add,
    0x31: parse_fob_remove,
    0x40: parse_flag_update,
    0x41: parse_flag_list,
    0x50: parse_kill,
    0x51: parse_chat,
    0x52: parse_tickets,
    0x53: parse_tickets,
    0x60: parse_rally_add,
    0x61: parse_rally_remove,
    0x70: parse_cache_add,
    0x71: parse_cache_remove,
    0x72: parse_cache_reveal,
    0x73: parse_intel_change,
    0x90: parse_proj_update,
    0x91: parse_proj_add,
    0x92: parse_proj_remove,
    0xA0: parse_revive,
    0xA1: parse_kit_allocated,
    0xA2: parse_squad_name,
    0xA3: parse_sl_orders,
    0xF0: parse_roundend,
    0xF1: parse_ticks,
}


def parse_messages(data: bytes) -> Iterator[tuple[int, Buffer]]:
    """Yield (type_byte, payload_buffer) tuples from raw demo bytes."""
    buf = Buffer(data)
    while buf.remaining() >= 2:
        msg_len = buf.read_uint16()
        if msg_len == 0 or buf.remaining() < msg_len:
            break
        msg_bytes = buf.read(msg_len)
        type_byte = msg_bytes[0]
        yield type_byte, Buffer(msg_bytes[1:])


def parse(data: bytes) -> Iterator[Message]:
    """Parse decompressed demo bytes and yield typed message objects."""
    for type_byte, payload_buf in parse_messages(data):
        if type_byte in MSG_PARSERS:
            yield MSG_PARSERS[type_byte](payload_buf)
