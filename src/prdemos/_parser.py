"""PRdemo binary parser.

Parser functions ordered by protocol opcode (0x00..0xF1), matching realitytracker
convention. Each takes a Buffer over one message body. Most return one message
for the whole body. Parsers in SINGLE_ENTRY_PARSERS read one entry each, and
`parse()` calls them until the body is used up (see `split_entries`).
"""

import struct
from collections.abc import Callable, Iterator

from prdemos._messages import (
    CacheAdd,
    CacheAddRecord,
    CacheRemove,
    CacheReveal,
    CacheRevealRecord,
    Chat,
    DodList,
    DodListRecord,
    DodPoint,
    FlagList,
    FlagListRecord,
    FlagUpdate,
    FobAdd,
    FobRemove,
    IntelChange,
    Kill,
    KitAllocated,
    MapInfo,
    Message,
    PlayerAdd,
    PlayerAddRecord,
    PlayerRemove,
    PlayerUpdate,
    PlayerUpdateRecord,
    PlayerVehicle,
    Position,
    ProjectileAdd,
    ProjectileRemove,
    ProjectileUpdate,
    ProjectileUpdateRecord,
    RallyAdd,
    RallyRemove,
    Revive,
    RoundEnd,
    ServerDetails,
    SLOrders,
    SLOrdersRecord,
    SquadName,
    TeamSquad,
    TicketsTeam1,
    TicketsTeam2,
    Ticks,
    UnknownMessage,
    VehicleAdd,
    VehicleDestroyed,
    VehicleUpdate,
    VehicleUpdateRecord,
)


class DemoError(Exception):
    """The demo's bytes are damaged: cut off, corrupt or malformed.

    The message says what is wrong and at which byte:

    - `data ends mid-message`: the server crashed mid-round. The demo is recorded
      uncompressed and compressed at round end or at the next server start, so the
      compressed data is intact but stops partway through the last message.
    - `cut off`: the compressed file itself is cut short, as when the server died while
      compressing it.
    - `malformed message`: a body its parser can't read exactly, with bytes missing or
      left over. This is how a desync shows: after stray bytes inside the file, every
      message boundary is in the wrong place.
    - `empty message`: a protocol message of length 0.
    - `not a valid zlib stream`: the file isn't a demo at all, such as a text file or
      one holding only zero bytes. Raised before any message.

    The format has no checksums, so damage is noticed only where the bytes stop fitting
    the format: messages just before a detected desync can already hold garbage. Catch
    it to keep what was read, or let it raise to skip damaged demos.
    """


class Buffer:
    """Read-only binary buffer with position tracking."""

    __slots__ = ("_data", "_pos")

    def __init__(self, data: bytes) -> None:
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

    def read_uint32(self) -> int:
        (val,) = struct.unpack_from("<I", self._data, self._pos)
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

    def read_team_squad(self) -> TeamSquad:
        """Read the packed team and squad byte.

        128 and up is team 2, the low 7 bits are the squad. Inverse of the
        writer's `(team - 1) * 128 + squad`.
        """
        v = self.read_uint8()
        return TeamSquad(team=2 if v >= 128 else 1, squad=v & 0x7F)

    def read_squad_and_leader(self) -> tuple[int, bool]:
        """Read PLAYER_UPDATE's packed squad byte as (squad, is_squad_leader).

        Same layout as the team and squad byte, but the high bit flags the
        squad leader instead of team 2. The low 7 bits are the squad.
        """
        v = self.read_uint8()
        return v & 0x7F, v >= 128

    @property
    def pos(self) -> int:
        return self._pos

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
        start_time=buf.read_uint32(),
        tickets1=buf.read_uint16(),
        tickets2=buf.read_uint16(),
        # Always written by the current writer; guarded in case older demos lack it.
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
        points = [
            DodPoint(buf.read_float(), buf.read_float()) for _ in range(num_points)
        ]
        dods.append(DodListRecord(team, inverted, dod_type, num_points, points))
    return DodList(dods)


# 0x10 PlayerUpdate


def parse_player_update(buf: Buffer) -> PlayerUpdate:  # noqa: C901, PLR0912 - one branch per flag bit, as in the spec
    players = []
    try:
        while buf.remaining() > 0:
            flags = buf.read_uint16()
            player = PlayerUpdateRecord(id=buf.read_uint8())
            if flags & 0x0001:
                player.team = buf.read_uint8()
            if flags & 0x0002:
                player.squad, player.is_squad_leader = buf.read_squad_and_leader()
            if flags & 0x0004:
                vehicle_id = buf.read_int16()
                if vehicle_id >= 0:
                    player.vehicle = PlayerVehicle(
                        id=vehicle_id,
                        seat_name=buf.read_string(),
                        seat_number=buf.read_uint8(),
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
            # 0x0080 and 0x0400 carry no data (set in full-state records, flags 0xFFFF)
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
    except struct.error, IndexError, ValueError:
        pass
    return PlayerUpdate(players)


# 0x11 PlayerAdd


def parse_player_add(buf: Buffer) -> PlayerAdd:
    players = []
    while buf.remaining() > 0:
        players.append(
            PlayerAddRecord(
                id=buf.read_uint8(),
                ign=buf.read_string(),
                hash=buf.read_string(),
                ip=buf.read_string(),
            )
        )
    return PlayerAdd(players)


# 0x12 PlayerRemove


def parse_player_remove(buf: Buffer) -> PlayerRemove:
    return PlayerRemove(buf.read_uint8())


# 0x20 VehicleUpdate


def parse_vehicle_update(buf: Buffer) -> VehicleUpdate:
    vehicles = []
    try:
        while buf.remaining() > 0:
            flags = buf.read_uint8()
            vehicle = VehicleUpdateRecord(id=buf.read_int16())
            if flags & 0x01:
                vehicle.team = buf.read_uint8()
            if flags & 0x02:
                vehicle.position = buf.read_position()
            if flags & 0x04:
                vehicle.rotation = buf.read_int16()
            if flags & 0x08:
                vehicle.health = buf.read_int16()
            vehicles.append(vehicle)
    except struct.error, IndexError:
        pass
    return VehicleUpdate(vehicles)


# 0x21 VehicleAdd


def parse_vehicle_add(buf: Buffer) -> VehicleAdd:
    return VehicleAdd(
        id=buf.read_int16(),
        name=buf.read_string(),
        max_health=buf.read_uint16(),
    )


# 0x22 VehicleDestroyed


def parse_vehicle_destroyed(buf: Buffer) -> VehicleDestroyed:
    return VehicleDestroyed(
        id=buf.read_int16(),
        is_killer_known=buf.read_bool(),
        killer=buf.read_uint8(),
    )


# 0x30 FobAdd


def parse_fob_add(buf: Buffer) -> FobAdd:
    return FobAdd(
        id=buf.read_int32(),
        team=buf.read_uint8(),
        position=buf.read_position(),
    )


# 0x31 FobRemove


def parse_fob_remove(buf: Buffer) -> FobRemove:
    return FobRemove(id=buf.read_int32())


# 0x40 FlagUpdate


def parse_flag_update(buf: Buffer) -> FlagUpdate:
    return FlagUpdate(buf.read_int16(), buf.read_uint8())


# 0x41 FlagList


def parse_flag_list(buf: Buffer) -> FlagList:
    flags = []
    while buf.remaining() > 0:
        flags.append(
            FlagListRecord(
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


# 0x52 TicketsTeam1


def parse_tickets_team1(buf: Buffer) -> TicketsTeam1:
    return TicketsTeam1(buf.read_int16())


# 0x53 TicketsTeam2


def parse_tickets_team2(buf: Buffer) -> TicketsTeam2:
    return TicketsTeam2(buf.read_int16())


# 0x60 RallyAdd


def parse_rally_add(buf: Buffer) -> RallyAdd:
    return RallyAdd(buf.read_team_squad(), buf.read_position())


# 0x61 RallyRemove


def parse_rally_remove(buf: Buffer) -> RallyRemove:
    return RallyRemove(buf.read_team_squad())


# 0x70 CacheAdd


def parse_cache_add(buf: Buffer) -> CacheAdd:
    caches = []
    while buf.remaining() > 0:
        caches.append(
            CacheAddRecord(
                id=buf.read_uint8(),
                position=buf.read_position(),
            )
        )
    return CacheAdd(caches)


# 0x71 CacheRemove


def parse_cache_remove(buf: Buffer) -> CacheRemove:
    return CacheRemove(buf.read_uint8())


# 0x72 CacheReveal


def parse_cache_reveal(buf: Buffer) -> CacheReveal:
    caches = []
    while buf.remaining() > 0:
        caches.append(CacheRevealRecord(id=buf.read_uint8()))
    return CacheReveal(caches)


# 0x73 IntelChange


def parse_intel_change(buf: Buffer) -> IntelChange:
    return IntelChange(buf.read_int8())


# 0x90 ProjectileUpdate


def parse_projectile_update(buf: Buffer) -> ProjectileUpdate:
    projectiles = []
    try:
        while buf.remaining() > 0:
            projectiles.append(
                ProjectileUpdateRecord(
                    id=buf.read_uint16(),
                    rotation=buf.read_int16(),
                    position=buf.read_position(),
                )
            )
    except struct.error, IndexError:
        pass
    return ProjectileUpdate(projectiles)


# 0x91 ProjectileAdd


def parse_projectile_add(buf: Buffer) -> ProjectileAdd:
    return ProjectileAdd(
        id=buf.read_uint16(),
        player_id=buf.read_uint8(),
        type=buf.read_uint8(),
        template_name=buf.read_string(),
        rotation=buf.read_int16(),
        position=buf.read_position(),
    )


# 0x92 ProjectileRemove


def parse_projectile_remove(buf: Buffer) -> ProjectileRemove:
    return ProjectileRemove(id=buf.read_uint16())


# 0xA0 Revive


def parse_revive(buf: Buffer) -> Revive:
    return Revive(buf.read_uint8(), buf.read_uint8())


# 0xA1 KitAllocated


def parse_kit_allocated(buf: Buffer) -> KitAllocated:
    return KitAllocated(buf.read_uint8(), buf.read_string())


# 0xA2 SquadName


def parse_squad_name(buf: Buffer) -> SquadName:
    return SquadName(buf.read_team_squad(), buf.read_string())


# 0xA3 SLOrders


def parse_sl_orders(buf: Buffer) -> SLOrders:
    orders = []
    while buf.remaining() > 0:
        orders.append(
            SLOrdersRecord(
                team_squad=buf.read_team_squad(),
                order_type=buf.read_int8(),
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


# Message dispatch tables

type Parser = Callable[[Buffer], Message]

# One message per protocol message, whatever the body holds.
MSG_PARSERS: dict[int, Parser] = {
    0x00: parse_server_details,
    0x01: parse_dod_list,
    0x10: parse_player_update,
    0x11: parse_player_add,
    0x12: parse_player_remove,
    0x20: parse_vehicle_update,
    0x22: parse_vehicle_destroyed,
    0x40: parse_flag_update,
    0x41: parse_flag_list,
    0x50: parse_kill,
    0x51: parse_chat,
    0x52: parse_tickets_team1,
    0x53: parse_tickets_team2,
    0x61: parse_rally_remove,
    0x70: parse_cache_add,
    0x71: parse_cache_remove,
    0x72: parse_cache_reveal,
    0x73: parse_intel_change,
    0x90: parse_projectile_update,
    0xA0: parse_revive,
    0xA1: parse_kit_allocated,
    0xA3: parse_sl_orders,
    0xF0: parse_roundend,
    0xF1: parse_ticks,
}

# Types the writer always sends with exactly one entry. Each parser reads one
# entry, and the entry's fields sit directly on the message.
SINGLE_ENTRY_PARSERS: dict[int, Parser] = {
    0x21: parse_vehicle_add,
    0x30: parse_fob_add,
    0x31: parse_fob_remove,
    0x60: parse_rally_add,
    0x91: parse_projectile_add,
    0x92: parse_projectile_remove,
    0xA2: parse_squad_name,
}


def split_entries(parse_entry: Parser, buf: Buffer) -> Iterator[Message]:
    """Yield one message per entry until the body is used up.

    Best-effort fallback: demo files hold one entry per protocol message for
    these types, so this normally yields once. Extra bytes are assumed to be
    well-formed entries of the same type, which nothing confirms.
    """
    yield parse_entry(buf)
    while buf.remaining() > 0:
        yield parse_entry(buf)


def parse_messages(data: bytes) -> Iterator[tuple[int, int, bytes]]:
    """Yield (offset, type_byte, payload) tuples from raw demo bytes.

    Raises DemoError if the data ends mid-message or holds an empty message.
    """
    buf = Buffer(data)
    while (offset := buf.pos) < len(data):
        if buf.remaining() < 2:
            msg = f"data ends mid-message at byte {offset}, in its length"
            raise DemoError(msg)
        msg_len = buf.read_uint16()
        if msg_len == 0:
            msg = f"empty message at byte {offset}"
            raise DemoError(msg)
        if buf.remaining() < msg_len:
            got = buf.remaining()
            msg = f"data ends mid-message at byte {offset}: {got} of {msg_len} bytes"
            raise DemoError(msg)
        msg_bytes = buf.read(msg_len)
        yield offset, msg_bytes[0], msg_bytes[1:]


def parse(data: bytes) -> Iterator[Message]:
    """Parse decompressed demo bytes and yield typed message objects.

    `read()` is this plus reading and decompressing the file, and it reports damage to
    the compressed data too. One message per protocol message, and `UnknownMessage` for
    a type byte this version doesn't know, so newer demos still parse.

    `VehicleAdd`, `FobAdd`, `FobRemove`, `RallyAdd`, `SquadName`, `ProjectileAdd` and
    `ProjectileRemove` hold one entry each, its fields directly on the message: the
    game's demo writer puts exactly one entry in each. If bytes remain after one, the
    parser reads the next entry and yields it as another message of the same type. No
    known demo holds such a protocol message: it is a best-effort fallback, not to rely
    on.

    Raises `DemoError` after the last whole message if the data is damaged. A known type
    whose body its parser doesn't read exactly counts as damage: it is how a desync
    shows, where stray bytes shift every message boundary.
    """
    for offset, type_byte, payload in parse_messages(data):
        buf = Buffer(payload)
        try:
            if (parser := MSG_PARSERS.get(type_byte)) is not None:
                msgs: tuple[Message, ...] = (parser(buf),)
            elif (parse_entry := SINGLE_ENTRY_PARSERS.get(type_byte)) is not None:
                msgs = tuple(split_entries(parse_entry, buf))
            else:
                yield UnknownMessage(type_byte, payload)
                continue
        except (struct.error, IndexError, ValueError) as e:
            raise _malformed(type_byte, offset, str(e)) from e
        if buf.remaining() != 0:
            read = len(payload) - buf.remaining()
            why = f"{len(payload)}-byte body, its parser read {read}"
            raise _malformed(type_byte, offset, why)
        yield from msgs


def _malformed(type_byte: int, offset: int, why: str) -> DemoError:
    return DemoError(f"malformed message 0x{type_byte:02X} at byte {offset}: {why}")
