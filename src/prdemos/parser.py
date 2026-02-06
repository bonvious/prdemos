"""Native binary parser for PRdemo files."""

import struct
import zlib
from pathlib import Path

from prdemos.messages import Message


class Buffer:
    """Read-only binary buffer with position tracking."""

    __slots__ = ("_data", "_pos")

    def __init__(self, data: bytes):
        self._data = data
        self._pos = 0

    def read(self, n: int) -> bytes:
        end = self._pos + n
        result = self._data[self._pos:end]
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
        result = self._data[self._pos:end].decode("latin-1")
        self._pos = end + 1
        return result

    def read_position(self) -> tuple[int, int, int]:
        x = self.read_int16()
        y = self.read_int16()
        z = self.read_int16()
        return (x, y, z)

    def remaining(self) -> int:
        return len(self._data) - self._pos


def parse_ticks(buf: Buffer) -> dict:
    return {"ticks": buf.read_uint8()}


def parse_roundend(buf: Buffer) -> dict:
    return {}


def parse_kill(buf: Buffer) -> dict:
    return {"attacker": buf.read_uint8(), "victim": buf.read_uint8(), "weapon": buf.read_string()}


def parse_revive(buf: Buffer) -> dict:
    return {"medic": buf.read_uint8(), "patient": buf.read_uint8()}


def parse_player_remove(buf: Buffer) -> dict:
    return {"id": buf.read_uint8()}


def parse_tickets(buf: Buffer) -> dict:
    return {"tickets": buf.read_int16()}


def parse_flag_update(buf: Buffer) -> dict:
    return {"id": buf.read_int16(), "new_owner": buf.read_uint8()}


def parse_intel_change(buf: Buffer) -> dict:
    return {"intel_count": buf.read_int8()}


def parse_chat(buf: Buffer) -> dict:
    return {"channel": buf.read_uint8(), "player_id": buf.read_uint8(), "message": buf.read_string()}


def parse_kit_allocated(buf: Buffer) -> dict:
    return {"player_id": buf.read_uint8(), "kit_name": buf.read_string()}


def parse_rally_add(buf: Buffer) -> dict:
    return {"team_and_squad": buf.read_uint8(), "position": buf.read_position()}


def parse_rally_remove(buf: Buffer) -> dict:
    return {"team_and_squad": buf.read_uint8()}


def parse_squad_name(buf: Buffer) -> dict:
    return {"team_and_squad": buf.read_uint8(), "squad_name": buf.read_string()}


def parse_player_add(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({
            "id": buf.read_uint8(),
            "ign": buf.read_string(),
            "hash": buf.read_string(),
            "ip": buf.read_string(),
        })
    return result


def parse_vehicle_add(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({
            "id": buf.read_int16(),
            "name": buf.read_string(),
            "max_health": buf.read_uint16(),
        })
    return result


def parse_vehicle_destroyed(buf: Buffer) -> dict:
    return {
        "id": buf.read_int16(),
        "is_killer_known": buf.read_bool(),
        "killer": buf.read_uint8(),
    }


def parse_fob_add(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({
            "id": buf.read_int32(),
            "team": buf.read_int8(),
            "position": buf.read_position(),
        })
    return result


def parse_fob_remove(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({"id": buf.read_int32()})
    return result


def parse_flag_list(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({
            "id": buf.read_int16(),
            "owner": buf.read_uint8(),
            "position": buf.read_position(),
            "radius": buf.read_uint16(),
        })
    return result


def parse_cache_add(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({
            "id": buf.read_uint8(),
            "position": buf.read_position(),
        })
    return result


def parse_cache_remove(buf: Buffer) -> dict:
    return {"id": buf.read_uint8()}


def parse_cache_reveal(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({"id": buf.read_uint8()})
    return result


def parse_sl_orders(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() > 0:
        result.append({
            "team_and_squad": buf.read_uint8(),
            "order_type": buf.read_uint8(),
            "position": buf.read_position(),
        })
    return result


def parse_dod_list(buf: Buffer) -> dict:
    team = buf.read_uint8()
    inverted = buf.read_uint8()
    dod_type = buf.read_uint8()
    num_points = buf.read_uint8()
    points = []
    for _ in range(num_points):
        points.append({"x": buf.read_float(), "z": buf.read_float()})
    return {
        "team": team,
        "inverted": inverted,
        "dod_type": dod_type,
        "num_points": num_points,
        "points": points,
    }


def parse_player_update(buf: Buffer) -> list[dict]:
    """Parse PLAYER_UPDATE message with flags-based conditional fields."""
    result = []
    try:
        while buf.remaining() >= 3:  # flags(2) + id(1) minimum
            flags = buf.read_uint16()
            player = {"id": buf.read_uint8()}
            if flags & 0x0001:
                player["team"] = buf.read_int8()
            if flags & 0x0002:
                player["squad"] = buf.read_uint8()
            if flags & 0x0004:
                vehicle_id = buf.read_int16()
                vehicle = {"id": vehicle_id}
                if vehicle_id >= 0:
                    vehicle["seat_name"] = buf.read_string()
                    vehicle["seat_number"] = buf.read_int8()
                player["vehicle"] = vehicle
            if flags & 0x0008:
                player["health"] = buf.read_int8()
            if flags & 0x0010:
                player["score"] = buf.read_int16()
            if flags & 0x0020:
                player["teamwork_score"] = buf.read_int16()
            if flags & 0x0040:
                player["kills"] = buf.read_int16()
            if flags & 0x0080:
                player["teamkills"] = buf.read_int16()
            if flags & 0x0100:
                player["deaths"] = buf.read_int16()
            if flags & 0x0200:
                player["ping"] = buf.read_int16()
            if flags & 0x0800:
                player["is_alive"] = buf.read_bool()
            if flags & 0x1000:
                player["is_joining"] = buf.read_bool()
            if flags & 0x2000:
                player["position"] = buf.read_position()
            if flags & 0x4000:
                player["rotation"] = buf.read_int16()
            if flags & 0x8000:
                player["kit_name"] = buf.read_string()
            result.append(player)
    except (struct.error, IndexError, ValueError):
        pass  # Buffer exhausted mid-item, stop parsing
    return result


def parse_server_details(buf: Buffer) -> dict:
    return {
        "version": buf.read_int32(),
        "demo_time_per_tick": buf.read_float(),
        "ip_port": buf.read_string(),
        "server_name": buf.read_string(),
        "max_players": buf.read_uint8(),
        "round_length": buf.read_uint16(),
        "briefing_time": buf.read_uint16(),
        "map": {
            "name": buf.read_string(),
            "gamemode": buf.read_string(),
            "layer": buf.read_uint8(),
        },
        "blufor_team": buf.read_string(),
        "opfor_team": buf.read_string(),
        "start_time": buf.read_int32(),
        "tickets1": buf.read_uint16(),
        "tickets2": buf.read_uint16(),
    }


def parse_vehicle_update(buf: Buffer) -> list[dict]:
    """Parse VEHICLE_UPDATE message with flags-based conditional fields."""
    result = []
    try:
        while buf.remaining() >= 3:  # flags(1) + id(2) minimum
            flags = buf.read_uint8()
            vehicle = {"id": buf.read_int16()}
            if flags & 0x01:
                vehicle["team"] = buf.read_int8()
            if flags & 0x02:
                vehicle["position"] = buf.read_position()
            if flags & 0x04:
                vehicle["rotation"] = buf.read_int16()
            if flags & 0x08:
                vehicle["health"] = buf.read_int8()
            result.append(vehicle)
    except (struct.error, IndexError):
        pass  # Buffer exhausted mid-item, stop parsing
    return result


def parse_proj_add(buf: Buffer) -> list[dict]:
    result = []
    try:
        while buf.remaining() > 0:
            result.append({
                "id": buf.read_uint16(),
                "player_id": buf.read_uint8(),
                "type": buf.read_uint8(),
                "template_name": buf.read_string(),
                "rotation": buf.read_int16(),
                "position": buf.read_position(),
            })
    except (struct.error, IndexError, ValueError):
        pass
    return result


def parse_proj_update(buf: Buffer) -> list[dict]:
    result = []
    try:
        while buf.remaining() >= 10:  # id(2) + rotation(2) + position(6)
            result.append({
                "id": buf.read_uint16(),
                "rotation": buf.read_int16(),
                "position": buf.read_position(),
            })
    except (struct.error, IndexError):
        pass
    return result


def parse_proj_remove(buf: Buffer) -> list[dict]:
    result = []
    while buf.remaining() >= 2:
        result.append({"id": buf.read_uint16()})
    return result


def parse_messages(data: bytes):
    """Yield (type_byte, payload_buffer) tuples from raw demo bytes."""
    buf = Buffer(data)
    while buf.remaining() >= 2:
        msg_len = buf.read_uint16()
        if msg_len == 0 or buf.remaining() < msg_len:
            break
        msg_bytes = buf.read(msg_len)
        type_byte = msg_bytes[0]
        yield type_byte, Buffer(msg_bytes[1:])


# Message type dispatch table: type_byte -> (name, parser_func)
MSG_PARSERS = {
    0x00: ("SERVER_DETAILS", parse_server_details),
    0x01: ("DOD_LIST", parse_dod_list),
    0x10: ("PLAYER_UPDATE", parse_player_update),
    0x11: ("PLAYER_ADD", parse_player_add),
    0x12: ("PLAYER_REMOVE", parse_player_remove),
    0x20: ("VEHICLE_UPDATE", parse_vehicle_update),
    0x21: ("VEHICLE_ADD", parse_vehicle_add),
    0x22: ("VEHICLE_DESTROYED", parse_vehicle_destroyed),
    0x30: ("FOB_ADD", parse_fob_add),
    0x31: ("FOB_REMOVE", parse_fob_remove),
    0x40: ("FLAG_UPDATE", parse_flag_update),
    0x41: ("FLAG_LIST", parse_flag_list),
    0x50: ("KILL", parse_kill),
    0x51: ("CHAT", parse_chat),
    0x52: ("TICKETS_TEAM1", parse_tickets),
    0x53: ("TICKETS_TEAM2", parse_tickets),
    0x60: ("RALLY_ADD", parse_rally_add),
    0x61: ("RALLY_REMOVE", parse_rally_remove),
    0x70: ("CACHE_ADD", parse_cache_add),
    0x71: ("CACHE_REMOVE", parse_cache_remove),
    0x72: ("CACHE_REVEAL", parse_cache_reveal),
    0x73: ("INTEL_CHANGE", parse_intel_change),
    0x90: ("PROJ_UPDATE", parse_proj_update),
    0x91: ("PROJ_ADD", parse_proj_add),
    0x92: ("PROJ_REMOVE", parse_proj_remove),
    0xA0: ("REVIVE", parse_revive),
    0xA1: ("KIT_ALLOCATED", parse_kit_allocated),
    0xA2: ("SQUAD_NAME", parse_squad_name),
    0xA3: ("SL_ORDERS", parse_sl_orders),
    0xF0: ("ROUND_END", parse_roundend),
    0xF1: ("TICKS", parse_ticks),
}


def read(path: Path | str):
    """Read a PRdemo file and yield Message objects."""
    with open(path, "rb") as f:
        data = zlib.decompress(f.read())
    for type_byte, payload_buf in parse_messages(data):
        if type_byte in MSG_PARSERS:
            name, parser = MSG_PARSERS[type_byte]
            yield Message(type=name, data=parser(payload_buf))
        # Skip unknown message types
