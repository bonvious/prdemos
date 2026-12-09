"""PRdemo binary parser.

Parser functions ordered by protocol opcode (0x00..0xF1), matching realitytracker convention.
"""

import struct
from typing import Iterator

from prdemos.messages import (
    Position,
    TeamSquad,
    # 0x00
    MapInfo,
    ServerDetails,
    # 0x01
    DodPoint,
    Dod,
    DodList,
    # 0x10
    PlayerVehicle,
    PlayerUpdate,
    PlayersUpdate,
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
    # 0xA3
    SLOrder,
    SLOrders,
    # 0xF0
    RoundEnd,
    # 0xF1
    Ticks,
    # Other
    UnknownMessage,
    Message,
)


class Buffer:
    """Read-only binary buffer with position tracking."""

    __slots__ = ("_data", "_pos")

    def __init__(self, data: bytes):
        self._data = data
        self._pos = 0

    def read(self, n: int) -> bytes:
        end = self._pos + n
        result = self._data[self._pos : end]
        self._pos = end
        return result

    def read_uint8(self) -> int:
        result = self._data[self._pos]
        self._pos += 1
        return result

    def read_int8(self) -> int:
        (val,) = struct.unpack_from("<b", self._data, self._pos)
        self._pos += 1
        return val

    def read_int16(self) -> int:
        (val,) = struct.unpack_from("<h", self._data, self._pos)
        self._pos += 2
        return val

    def read_uint16(self) -> int:
        (val,) = struct.unpack_from("<H", self._data, self._pos)
        self._pos += 2
        return val

    def read_int32(self) -> int:
        (val,) = struct.unpack_from("<i", self._data, self._pos)
        self._pos += 4
        return val

    def read_float(self) -> float:
        (val,) = struct.unpack_from("<f", self._data, self._pos)
        self._pos += 4
        return val

    def read_bool(self) -> bool:
        val = self._data[self._pos]
        self._pos += 1
        return val != 0

    def read_string(self) -> str:
        end = self._data.index(b"\x00", self._pos)
        result = self._data[self._pos : end].decode("latin-1")
        self._pos = end + 1
        return result

    def read_position(self) -> Position:
        x = self.read_int16()
        y = self.read_int16()
        z = self.read_int16()
        return Position(x, y, z)

    def remaining(self) -> int:
        return len(self._data) - self._pos


# 0x00 ServerDetails


def parse_server_details(buf: Buffer) -> ServerDetails:
    return ServerDetails(
        version=buf.read_int32(),
        demo_time_per_tick=buf.read_float(),
        ip_port=buf.read_string(),
        server_name=buf.read_string(),
        max_players=buf.read_uint8(),
        round_length=buf.read_uint16(),
        briefing_time=buf.read_uint16(),
        map=MapInfo(
            name=buf.read_string(),
            gamemode=buf.read_string(),
            layer=buf.read_uint8(),
        ),
        opfor_team=buf.read_string(),
        blufor_team=buf.read_string(),
        start_time=buf.read_int32(),
        tickets1=buf.read_uint16(),
        tickets2=buf.read_uint16(),
        # Added Oct 2018; absent in older demos. RT defaults to 2 — may be actual writer default.
        map_size=buf.read_float() if buf.remaining() >= 4 else None,
    )


# 0x01 DodList


def parse_dod_list(buf: Buffer) -> DodList:
    dods = []
    while buf.remaining() > 0:
        team = buf.read_uint8()
        inverted = buf.read_uint8()
        dod_type = buf.read_uint8()
        num_points = buf.read_uint8()
        points = []
        for _ in range(num_points):
            points.append(DodPoint(buf.read_float(), buf.read_float()))
        dods.append(Dod(team, inverted, dod_type, num_points, points))
    return DodList(dods)


# 0x10 PlayerUpdate


def parse_player_update(buf: Buffer) -> PlayersUpdate:
    players = []
    try:
        while buf.remaining() > 0:
            flags = buf.read_uint16()
            player = PlayerUpdate(id=buf.read_uint8())
            if flags & 0x0001:
                player.team = buf.read_int8()
            if flags & 0x0002:
                sqd = buf.read_uint8()
                player.squad = sqd & 0x7F
                player.is_squad_leader = sqd >= 128
            if flags & 0x0004:
                vehicle_id = buf.read_int16()
                if vehicle_id >= 0:
                    player.vehicle = PlayerVehicle(
                        id=vehicle_id,
                        seat_name=buf.read_string(),
                        seat_number=buf.read_int8(),
                    )
                else:
                    player.vehicle = PlayerVehicle(id=vehicle_id)
            if flags & 0x0008:
                player.health = buf.read_int8()
            if flags & 0x0010:
                player.score = buf.read_int16()
            if flags & 0x0020:
                player.teamwork_score = buf.read_int16()
            if flags & 0x0040:
                player.kills = buf.read_int16()
            # 0x0080 is unused (TEAMKILLS placeholder in realitytracker, not in protocol)
            if flags & 0x0100:
                player.deaths = buf.read_int16()
            if flags & 0x0200:
                player.ping = buf.read_int16()
            if flags & 0x0800:
                player.is_alive = buf.read_bool()
            if flags & 0x1000:
                player.is_joining = buf.read_bool()
            if flags & 0x2000:
                player.position = buf.read_position()
            if flags & 0x4000:
                player.rotation = buf.read_int16()
            if flags & 0x8000:
                player.kit_name = buf.read_string()
            players.append(player)
    except (struct.error, IndexError, ValueError):
        pass
    return PlayersUpdate(players)


# 0x11 PlayerAdd


def parse_player_add(buf: Buffer) -> PlayersAdd:
    players = []
    while buf.remaining() > 0:
        players.append(
            PlayerAdd(
                id=buf.read_uint8(),
                ign=buf.read_string(),
                hash=buf.read_string(),
                ip=buf.read_string(),
            )
        )
    return PlayersAdd(players)


# 0x12 PlayerRemove


def parse_player_remove(buf: Buffer) -> PlayerRemove:
    return PlayerRemove(buf.read_uint8())


# 0x20 VehicleUpdate


def parse_vehicle_update(buf: Buffer) -> VehiclesUpdate:
    vehicles = []
    try:
        while buf.remaining() > 0:
            flags = buf.read_uint8()
            vehicle = VehicleUpdate(id=buf.read_int16())
            if flags & 0x01:
                vehicle.team = buf.read_int8()
            if flags & 0x02:
                vehicle.position = buf.read_position()
            if flags & 0x04:
                vehicle.rotation = buf.read_int16()
            if flags & 0x08:
                vehicle.health = buf.read_int16()
            vehicles.append(vehicle)
    except (struct.error, IndexError):
        pass
    return VehiclesUpdate(vehicles)


# 0x21 VehicleAdd


def parse_vehicle_add(buf: Buffer) -> VehiclesAdd:
    vehicles = []
    while buf.remaining() > 0:
        vehicles.append(
            VehicleAdd(
                id=buf.read_int16(),
                name=buf.read_string(),
                max_health=buf.read_uint16(),
            )
        )
    return VehiclesAdd(vehicles)


# 0x22 VehicleDestroyed


def parse_vehicle_destroyed(buf: Buffer) -> VehicleDestroyed:
    return VehicleDestroyed(
        id=buf.read_int16(),
        is_killer_known=buf.read_bool(),
        killer=buf.read_uint8(),
    )


# 0x30 FobAdd


def parse_fob_add(buf: Buffer) -> FobsAdd:
    fobs = []
    while buf.remaining() > 0:
        fobs.append(
            FobAdd(
                id=buf.read_int32(),
                team=buf.read_int8(),
                position=buf.read_position(),
            )
        )
    return FobsAdd(fobs)


# 0x31 FobRemove


def parse_fob_remove(buf: Buffer) -> FobsRemove:
    fobs = []
    while buf.remaining() > 0:
        fobs.append(FobRemove(id=buf.read_int32()))
    return FobsRemove(fobs)


# 0x40 FlagUpdate


def parse_flag_update(buf: Buffer) -> FlagUpdate:
    return FlagUpdate(buf.read_int16(), buf.read_uint8())


# 0x41 FlagList


def parse_flag_list(buf: Buffer) -> FlagList:
    flags = []
    while buf.remaining() > 0:
        flags.append(
            Flag(
                id=buf.read_int16(),
                owner=buf.read_uint8(),
                position=buf.read_position(),
                radius=buf.read_uint16(),
            )
        )
    return FlagList(flags)


# 0x50 Kill


def parse_kill(buf: Buffer) -> Kill:
    return Kill(buf.read_uint8(), buf.read_uint8(), buf.read_string())


# 0x51 Chat


def parse_chat(buf: Buffer) -> Chat:
    return Chat(buf.read_uint8(), buf.read_uint8(), buf.read_string())


# 0x52/0x53 Tickets


def parse_tickets_team1(buf: Buffer) -> Tickets:
    return Tickets(1, buf.read_int16())


def parse_tickets_team2(buf: Buffer) -> Tickets:
    return Tickets(2, buf.read_int16())


# 0x60 RallyAdd


def parse_rally_add(buf: Buffer) -> RalliesAdd:
    rallies = []
    while buf.remaining() > 0:
        rallies.append(
            RallyAdd(TeamSquad.from_packed(buf.read_uint8()), buf.read_position())
        )
    return RalliesAdd(rallies)


# 0x61 RallyRemove


def parse_rally_remove(buf: Buffer) -> RallyRemove:
    return RallyRemove(TeamSquad.from_packed(buf.read_uint8()))


# 0x70 CacheAdd


def parse_cache_add(buf: Buffer) -> CachesAdd:
    caches = []
    while buf.remaining() > 0:
        caches.append(
            CacheAdd(
                id=buf.read_uint8(),
                position=buf.read_position(),
            )
        )
    return CachesAdd(caches)


# 0x71 CacheRemove


def parse_cache_remove(buf: Buffer) -> CacheRemove:
    return CacheRemove(buf.read_uint8())


# 0x72 CacheReveal


def parse_cache_reveal(buf: Buffer) -> CachesReveal:
    caches = []
    while buf.remaining() > 0:
        caches.append(CacheReveal(id=buf.read_uint8()))
    return CachesReveal(caches)


# 0x73 IntelChange


def parse_intel_change(buf: Buffer) -> IntelChange:
    return IntelChange(buf.read_int8())


# 0x90 ProjUpdate


def parse_proj_update(buf: Buffer) -> ProjsUpdate:
    projs = []
    try:
        while buf.remaining() > 0:
            projs.append(
                ProjUpdate(
                    id=buf.read_uint16(),
                    rotation=buf.read_int16(),
                    position=buf.read_position(),
                )
            )
    except (struct.error, IndexError):
        pass
    return ProjsUpdate(projs)


# 0x91 ProjAdd


def parse_proj_add(buf: Buffer) -> ProjsAdd:
    projs = []
    try:
        while buf.remaining() > 0:
            projs.append(
                ProjAdd(
                    id=buf.read_uint16(),
                    player_id=buf.read_uint8(),
                    type=buf.read_uint8(),
                    template_name=buf.read_string(),
                    rotation=buf.read_int16(),
                    position=buf.read_position(),
                )
            )
    except (struct.error, IndexError, ValueError):
        pass
    return ProjsAdd(projs)


# 0x92 ProjRemove


def parse_proj_remove(buf: Buffer) -> ProjsRemove:
    projs = []
    while buf.remaining() > 0:
        projs.append(ProjRemove(id=buf.read_uint16()))
    return ProjsRemove(projs)


# 0xA0 Revive


def parse_revive(buf: Buffer) -> Revive:
    return Revive(buf.read_uint8(), buf.read_uint8())


# 0xA1 KitAllocated


def parse_kit_allocated(buf: Buffer) -> KitAllocated:
    return KitAllocated(buf.read_uint8(), buf.read_string())


# 0xA2 SquadName


def parse_squad_names(buf: Buffer) -> SquadNames:
    names = []
    while buf.remaining() > 0:
        names.append(
            SquadName(TeamSquad.from_packed(buf.read_uint8()), buf.read_string())
        )
    return SquadNames(names)


# 0xA3 SLOrders


def parse_sl_orders(buf: Buffer) -> SLOrders:
    orders = []
    while buf.remaining() > 0:
        orders.append(
            SLOrder(
                team_squad=TeamSquad.from_packed(buf.read_uint8()),
                order_type=buf.read_uint8(),
                position=buf.read_position(),
            )
        )
    return SLOrders(orders)


# 0xF0 RoundEnd


def parse_roundend(_buf: Buffer) -> RoundEnd:
    return RoundEnd()


# 0xF1 Ticks


def parse_ticks(buf: Buffer) -> Ticks:
    return Ticks(buf.read_uint8())


# Message dispatch table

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
    0x52: parse_tickets_team1,
    0x53: parse_tickets_team2,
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
    0xA2: parse_squad_names,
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
        else:
            yield UnknownMessage(type_byte, payload_buf._data)
