"""Tests for native binary parser."""

import struct
import zlib
from prdemos.parser import (
    Buffer, parse_messages, parse,
    parse_kill, parse_revive, parse_ticks, parse_roundend,
    parse_player_remove, parse_tickets, parse_flag_update,
    parse_intel_change, parse_chat, parse_kit_allocated,
    parse_rally_add, parse_rally_remove, parse_squad_name,
    parse_player_add, parse_vehicle_add, parse_vehicle_destroyed,
    parse_fob_add, parse_fob_remove, parse_flag_list,
    parse_cache_add, parse_cache_remove, parse_cache_reveal,
    parse_sl_orders, parse_dod_list,
    parse_player_update, parse_vehicle_update, parse_server_details,
)


class TestBuffer:
    def test_read_bytes(self):
        buf = Buffer(b"\x01\x02\x03")
        assert buf.read(2) == b"\x01\x02"
        assert buf.read(1) == b"\x03"

    def test_read_uint8(self):
        buf = Buffer(b"\xff")
        assert buf.read_uint8() == 255

    def test_read_int16(self):
        buf = Buffer(b"\x01\x00\xff\xff")
        assert buf.read_int16() == 1
        assert buf.read_int16() == -1

    def test_read_uint16(self):
        buf = Buffer(b"\xe8\x03")
        assert buf.read_uint16() == 1000

    def test_read_int32(self):
        buf = Buffer(b"\x01\x00\x00\x00")
        assert buf.read_int32() == 1

    def test_read_float(self):
        buf = Buffer(b"\x00\x00\x80\x3f")
        assert buf.read_float() == 1.0

    def test_read_bool(self):
        buf = Buffer(b"\x01\x00")
        assert buf.read_bool() is True
        assert buf.read_bool() is False

    def test_read_string(self):
        buf = Buffer(b"hello\x00world\x00")
        assert buf.read_string() == "hello"
        assert buf.read_string() == "world"

    def test_remaining(self):
        buf = Buffer(b"\x01\x02\x03")
        buf.read(1)
        assert buf.remaining() == 2


class TestMessageFraming:
    def _frame(self, type_byte: int, payload: bytes = b"") -> bytes:
        """Build a length-prefixed message: [uint16 length][type byte][payload]."""
        msg = bytes([type_byte]) + payload
        return struct.pack("<H", len(msg)) + msg

    def test_parse_messages_yields_type_and_payload(self):
        # TICKS message (0xF1) with 1-byte payload
        raw = self._frame(0xF1, b"\x03")
        msgs = list(parse_messages(raw))
        assert len(msgs) == 1
        assert msgs[0][0] == 0xF1
        assert isinstance(msgs[0][1], Buffer)

    def test_parse_messages_multiple(self):
        # Two KILL messages (0x50): attacker=1, victim=2, weapon="ak\x00"
        kill_payload = b"\x01\x02ak\x00"
        raw = self._frame(0x50, kill_payload) + self._frame(0x50, kill_payload)
        msgs = list(parse_messages(raw))
        assert len(msgs) == 2

    def test_parse_messages_empty_payload(self):
        # ROUNDEND (0xF0) has no payload beyond type byte
        raw = self._frame(0xF0)
        msgs = list(parse_messages(raw))
        assert len(msgs) == 1
        assert msgs[0][0] == 0xF0


class TestSimpleParsers:
    def test_parse_ticks(self):
        buf = Buffer(b"\x03")
        assert parse_ticks(buf) == {"ticks": 3}

    def test_parse_roundend(self):
        buf = Buffer(b"")
        assert parse_roundend(buf) == {}

    def test_parse_kill(self):
        buf = Buffer(b"\x01\x02ak47\x00")
        assert parse_kill(buf) == {"attacker": 1, "victim": 2, "weapon": "ak47"}

    def test_parse_revive(self):
        buf = Buffer(b"\x03\x07")
        assert parse_revive(buf) == {"medic": 3, "patient": 7}

    def test_parse_player_remove(self):
        buf = Buffer(b"\x05")
        assert parse_player_remove(buf) == {"id": 5}

    def test_parse_tickets(self):
        buf = Buffer(b"\xe8\x03")  # 1000 as int16 LE
        assert parse_tickets(buf) == {"tickets": 1000}

    def test_parse_flag_update(self):
        buf = Buffer(b"\x02\x00\x01")  # id=2, new_owner=1
        assert parse_flag_update(buf) == {"id": 2, "new_owner": 1}

    def test_parse_intel_change(self):
        buf = Buffer(b"\xfe")  # -2 as int8
        assert parse_intel_change(buf) == {"intel_count": -2}

    def test_parse_chat(self):
        buf = Buffer(b"\x10\x03hey\x00")
        assert parse_chat(buf) == {"channel": 16, "player_id": 3, "message": "hey"}

    def test_parse_kit_allocated(self):
        buf = Buffer(b"\x02rifleman\x00")
        assert parse_kit_allocated(buf) == {"player_id": 2, "kit_name": "rifleman"}

    def test_parse_rally_add(self):
        buf = Buffer(b"\x83\x01\x00\x02\x00\x03\x00")  # team_and_squad=0x83, pos=(1,2,3)
        assert parse_rally_add(buf) == {"team_and_squad": 0x83, "position": (1, 2, 3)}

    def test_parse_rally_remove(self):
        buf = Buffer(b"\x83")
        assert parse_rally_remove(buf) == {"team_and_squad": 0x83}

    def test_parse_squad_name(self):
        buf = Buffer(b"\x82Alpha\x00")
        assert parse_squad_name(buf) == {"team_and_squad": 0x82, "squad_name": "Alpha"}


class TestListParsers:
    def test_parse_player_add(self):
        # Two players: id=1 name="A" hash="" ip="" then id=2 name="B" hash="" ip=""
        raw = b"\x01A\x00\x00\x00\x02B\x00\x00\x00"
        assert parse_player_add(Buffer(raw)) == [
            {"id": 1, "ign": "A", "hash": "", "ip": ""},
            {"id": 2, "ign": "B", "hash": "", "ip": ""},
        ]

    def test_parse_vehicle_add(self):
        # id=10 (int16), name="tank\0", max_health=1000 (uint16)
        raw = b"\x0a\x00tank\x00\xe8\x03"
        assert parse_vehicle_add(Buffer(raw)) == [
            {"id": 10, "name": "tank", "max_health": 1000},
        ]

    def test_parse_vehicle_destroyed(self):
        buf = Buffer(b"\x05\x00\x01\x03")  # id=5, is_killer_known=True, killer=3
        assert parse_vehicle_destroyed(buf) == {"id": 5, "is_killer_known": True, "killer": 3}

    def test_parse_fob_add(self):
        # id=1 (int32), team=2, pos=(10,20,30)
        raw = b"\x01\x00\x00\x00\x02\x0a\x00\x14\x00\x1e\x00"
        assert parse_fob_add(Buffer(raw)) == [
            {"id": 1, "team": 2, "position": (10, 20, 30)},
        ]

    def test_parse_fob_remove(self):
        raw = b"\x01\x00\x00\x00\x02\x00\x00\x00"
        assert parse_fob_remove(Buffer(raw)) == [{"id": 1}, {"id": 2}]

    def test_parse_flag_list(self):
        # id=1 (int16), owner=2, pos=(10,20,30), radius=50
        raw = b"\x01\x00\x02\x0a\x00\x14\x00\x1e\x00\x32\x00"
        result = parse_flag_list(Buffer(raw))
        assert result == [{"id": 1, "owner": 2, "position": (10, 20, 30), "radius": 50}]

    def test_parse_cache_add(self):
        raw = b"\x05\x0a\x00\x14\x00\x1e\x00"
        assert parse_cache_add(Buffer(raw)) == [{"id": 5, "position": (10, 20, 30)}]

    def test_parse_cache_remove(self):
        assert parse_cache_remove(Buffer(b"\x05")) == {"id": 5}

    def test_parse_cache_reveal(self):
        assert parse_cache_reveal(Buffer(b"\x05\x06")) == [{"id": 5}, {"id": 6}]

    def test_parse_sl_orders(self):
        raw = b"\x83\x05\x0a\x00\x14\x00\x1e\x00"
        assert parse_sl_orders(Buffer(raw)) == [
            {"team_and_squad": 0x83, "order_type": 5, "position": (10, 20, 30)},
        ]

    def test_parse_dod_list(self):
        # team=1, inverted=0, dod_type=0, num_points=1, point: x=1.0 z=2.0
        raw = b"\x01\x00\x00\x01\x00\x00\x80\x3f\x00\x00\x00\x40"
        result = parse_dod_list(Buffer(raw))
        assert result["team"] == 1
        assert result["num_points"] == 1
        assert len(result["points"]) == 1
        assert result["points"][0]["x"] == 1.0
        assert result["points"][0]["z"] == 2.0


class TestPlayerUpdate:
    def test_minimal_update(self):
        # flags=0x0001 (team only), id=5, team=2
        raw = b"\x01\x00\x05\x02"
        result = parse_player_update(Buffer(raw))
        assert len(result) == 1
        assert result[0]["id"] == 5
        assert result[0]["team"] == 2

    def test_position_and_rotation(self):
        # flags=0x6000 (position + rotation), id=3, pos=(100,200,300), rotation=45
        raw = b"\x00\x60\x03\x64\x00\xc8\x00\x2c\x01\x2d\x00"
        result = parse_player_update(Buffer(raw))
        assert result[0]["id"] == 3
        assert result[0]["position"] == (100, 200, 300)
        assert result[0]["rotation"] == 45

    def test_vehicle_with_seat(self):
        # flags=0x0004 (vehicle), id=7, vehicle_id=10, seat_name="driver\0", seat_number=0
        raw = b"\x04\x00\x07\x0a\x00driver\x00\x00"
        result = parse_player_update(Buffer(raw))
        assert result[0]["id"] == 7
        assert result[0]["vehicle"]["id"] == 10
        assert result[0]["vehicle"]["seat_name"] == "driver"
        assert result[0]["vehicle"]["seat_number"] == 0

    def test_vehicle_negative_id(self):
        # flags=0x0004 (vehicle), id=7, vehicle_id=-1 (no vehicle, no seat fields)
        raw = b"\x04\x00\x07\xff\xff"
        result = parse_player_update(Buffer(raw))
        assert result[0]["id"] == 7
        assert result[0]["vehicle"]["id"] == -1
        assert "seat_name" not in result[0]["vehicle"]

    def test_kit_name(self):
        # flags=0x8000 (kit_name), id=2, kit_name="medic\0"
        raw = b"\x00\x80\x02medic\x00"
        result = parse_player_update(Buffer(raw))
        assert result[0]["id"] == 2
        assert result[0]["kit_name"] == "medic"

    def test_multiple_players(self):
        # Two players: flags=0x0001, id=1, team=1 then flags=0x0001, id=2, team=2
        raw = b"\x01\x00\x01\x01\x01\x00\x02\x02"
        result = parse_player_update(Buffer(raw))
        assert len(result) == 2
        assert result[0] == {"id": 1, "team": 1}
        assert result[1] == {"id": 2, "team": 2}


class TestParse:
    def test_parse_fixture(self):
        from pathlib import Path
        fixture = Path(__file__).parent / "fixtures" / "small.PRdemo"
        with open(fixture, "rb") as f:
            data = zlib.decompress(f.read())
        msgs = list(parse(data))
        # small.PRdemo has 50 messages per existing tests
        assert len(msgs) == 50
        # First message should be SERVER_DETAILS
        assert msgs[0].type == "SERVER_DETAILS"
        assert "map" in msgs[0].data


class TestServerDetails:
    def test_parse_server_details(self):
        # Build a minimal SERVER_DETAILS payload
        raw = (
            b"\x01\x00\x00\x00"  # version=1 (int32)
            b"\x00\x00\x80\x3f"  # demo_time_per_tick=1.0 (float)
            b"1.2.3.4:1234\x00"  # ip_port
            b"Test Server\x00"  # server_name
            b"\x40"  # max_players=64
            b"\x84\x03"  # round_length=900
            b"\x3c\x00"  # briefing_time=60
            b"kashan_desert\x00"  # map_name
            b"gpm_cq\x00"  # map_gamemode
            b"\x40"  # map_layer=64
            b"USA\x00"  # blufor_team
            b"MEC\x00"  # opfor_team
            b"\x00\x00\x00\x00"  # start_time=0 (timestamp)
            b"\xe8\x03"  # tickets1=1000
            b"\xd0\x07"  # tickets2=2000
        )
        result = parse_server_details(Buffer(raw))
        assert result["version"] == 1
        assert result["demo_time_per_tick"] == 1.0
        assert result["ip_port"] == "1.2.3.4:1234"
        assert result["server_name"] == "Test Server"
        assert result["max_players"] == 64
        assert result["round_length"] == 900
        assert result["briefing_time"] == 60
        assert result["map"]["name"] == "kashan_desert"
        assert result["map"]["gamemode"] == "gpm_cq"
        assert result["map"]["layer"] == 64
        assert result["blufor_team"] == "USA"
        assert result["opfor_team"] == "MEC"
        assert result["tickets1"] == 1000
        assert result["tickets2"] == 2000


class TestVehicleUpdate:
    def test_team_only(self):
        # flags=0x01 (team), id=5, team=2
        raw = b"\x01\x05\x00\x02"
        result = parse_vehicle_update(Buffer(raw))
        assert len(result) == 1
        assert result[0]["id"] == 5
        assert result[0]["team"] == 2

    def test_position_and_rotation(self):
        # flags=0x06 (position + rotation), id=10, pos=(100,200,300), rotation=90
        raw = b"\x06\x0a\x00\x64\x00\xc8\x00\x2c\x01\x5a\x00"
        result = parse_vehicle_update(Buffer(raw))
        assert result[0]["id"] == 10
        assert result[0]["position"] == (100, 200, 300)
        assert result[0]["rotation"] == 90

    def test_health(self):
        # flags=0x08 (health), id=3, health=75
        raw = b"\x08\x03\x00\x4b"
        result = parse_vehicle_update(Buffer(raw))
        assert result[0]["id"] == 3
        assert result[0]["health"] == 75

    def test_multiple_vehicles(self):
        # Two vehicles: flags=0x01, id=1, team=1 then flags=0x01, id=2, team=2
        raw = b"\x01\x01\x00\x01\x01\x02\x00\x02"
        result = parse_vehicle_update(Buffer(raw))
        assert len(result) == 2
        assert result[0] == {"id": 1, "team": 1}
        assert result[1] == {"id": 2, "team": 2}
