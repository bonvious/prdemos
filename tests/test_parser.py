"""Tests for native binary parser."""

import struct
import zlib
from pathlib import Path

import prdemos
from prdemos._parser import (
    Buffer,
    parse_cache_add,
    parse_cache_remove,
    parse_cache_reveal,
    parse_chat,
    parse_dod_list,
    parse_flag_list,
    parse_flag_update,
    parse_fob_add,
    parse_fob_remove,
    parse_intel_change,
    parse_kill,
    parse_kit_allocated,
    parse_messages,
    parse_player_add,
    parse_player_remove,
    parse_player_update,
    parse_rally_add,
    parse_rally_remove,
    parse_revive,
    parse_roundend,
    parse_server_details,
    parse_sl_orders,
    parse_squad_names,
    parse_tickets_team1,
    parse_ticks,
    parse_vehicle_add,
    parse_vehicle_destroyed,
    parse_vehicle_update,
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

    def test_read_uint32(self):
        buf = Buffer(b"\x00\x00\x00\x80")
        assert buf.read_uint32() == 2**31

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

    def test_read_position(self):
        buf = Buffer(b"\x01\x00\x02\x00\x03\x00")
        pos = buf.read_position()
        assert pos == prdemos.Position(1, 2, 3)
        assert pos.x == 1
        assert pos.y == 2
        assert pos.z == 3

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
        raw = self._frame(0xF1, b"\x03")
        msgs = list(parse_messages(raw))
        assert len(msgs) == 1
        assert msgs[0][0] == 0xF1
        assert msgs[0][1] == b"\x03"

    def test_parse_messages_multiple(self):
        kill_payload = b"\x01\x02ak\x00"
        raw = self._frame(0x50, kill_payload) + self._frame(0x50, kill_payload)
        msgs = list(parse_messages(raw))
        assert len(msgs) == 2

    def test_parse_messages_empty_payload(self):
        raw = self._frame(0xF0)
        msgs = list(parse_messages(raw))
        assert len(msgs) == 1
        assert msgs[0][0] == 0xF0


class TestCombatParsers:
    def test_parse_kill(self):
        buf = Buffer(b"\x01\x02ak47\x00")
        result = parse_kill(buf)
        assert result == prdemos.Kill(attacker=1, victim=2, weapon="ak47")

    def test_parse_revive(self):
        buf = Buffer(b"\x03\x07")
        result = parse_revive(buf)
        assert result == prdemos.Revive(medic=3, patient=7)

    def test_parse_chat(self):
        buf = Buffer(b"\x10\x03hey\x00")
        result = parse_chat(buf)
        assert result == prdemos.Chat(channel=16, player_id=3, message="hey")


class TestMetaParsers:
    def test_parse_ticks(self):
        buf = Buffer(b"\x03")
        result = parse_ticks(buf)
        assert result == prdemos.Ticks(ticks=3)

    def test_parse_roundend(self):
        buf = Buffer(b"")
        result = parse_roundend(buf)
        assert result == prdemos.RoundEnd()

    def test_parse_server_details(self):
        raw = (
            b"\x01\x00\x00\x00"  # version=1
            b"\x00\x00\x80\x3f"  # demo_time_per_tick=1.0
            b"1.2.3.4:1234\x00"
            b"Test Server\x00"
            b"\x40"  # max_players=64
            b"\x84\x03"  # round_length=900
            b"\x3c\x00"  # briefing_time=60
            b"kashan_desert\x00"
            b"gpm_cq\x00"
            b"\x40"  # map_layer=64
            b"USA\x00"
            b"MEC\x00"
            b"\x00\x00\x00\x80"  # start_time=2**31 (uint32)
            b"\xe8\x03"  # tickets1=1000
            b"\xd0\x07"  # tickets2=2000
        )
        result = parse_server_details(Buffer(raw))
        assert result.version == 1
        assert result.demo_time_per_tick == 1.0
        assert result.ip_port == "1.2.3.4:1234"
        assert result.server_name == "Test Server"
        assert result.max_players == 64
        assert result.map == prdemos.MapInfo(
            name="kashan_desert", gamemode="gpm_cq", layer=64
        )
        assert result.opfor_team == "USA"
        assert result.blufor_team == "MEC"
        assert result.start_time == 2**31
        assert result.tickets1 == 1000
        assert result.tickets2 == 2000


class TestPlayerParsers:
    def test_parse_player_add(self):
        raw = b"\x01A\x00\x00\x00\x02B\x00\x00\x00"
        result = parse_player_add(Buffer(raw))
        assert result == prdemos.PlayersAdd(
            players=[
                prdemos.PlayerAdd(id=1, ign="A", hash="", ip=""),
                prdemos.PlayerAdd(id=2, ign="B", hash="", ip=""),
            ]
        )

    def test_parse_player_remove(self):
        buf = Buffer(b"\x05")
        result = parse_player_remove(buf)
        assert result == prdemos.PlayerRemove(id=5)

    def test_parse_player_update_minimal(self):
        raw = b"\x01\x00\x05\x02"  # flags=0x0001, id=5, team=2
        result = parse_player_update(Buffer(raw))
        assert len(result.players) == 1
        assert result.players[0].id == 5
        assert result.players[0].team == 2

    def test_parse_player_update_position(self):
        raw = b"\x00\x60\x03\x64\x00\xc8\x00\x2c\x01\x2d\x00"  # flags=0x6000, id=3
        result = parse_player_update(Buffer(raw))
        assert result.players[0].position == prdemos.Position(100, 200, 300)
        assert result.players[0].rotation == 45

    def test_parse_player_update_vehicle_with_seat(self):
        raw = b"\x04\x00\x07\x0a\x00driver\x00\x00"
        result = parse_player_update(Buffer(raw))
        assert result.players[0].vehicle == prdemos.PlayerVehicle(
            id=10, seat_name="driver", seat_number=0
        )

    def test_parse_player_update_team_and_seat_unsigned(self):
        raw = b"\x05\x00\x07\xc8\x0a\x00driver\x00\xc8"  # flags=team|vehicle
        player = parse_player_update(Buffer(raw)).players[0]
        assert player.team == 200
        assert player.vehicle.seat_number == 200

    def test_parse_player_update_vehicle_negative_id(self):
        raw = b"\x04\x00\x07\xff\xff"
        result = parse_player_update(Buffer(raw))
        assert result.players[0].vehicle.id == -1
        assert result.players[0].vehicle.seat_name is None

    def test_parse_kit_allocated(self):
        buf = Buffer(b"\x02rifleman\x00")
        result = parse_kit_allocated(buf)
        assert result == prdemos.KitAllocated(player_id=2, kit_name="rifleman")


class TestVehicleParsers:
    def test_parse_vehicle_add(self):
        raw = b"\x0a\x00tank\x00\xe8\x03"
        result = parse_vehicle_add(Buffer(raw))
        assert result == prdemos.VehiclesAdd(
            vehicles=[prdemos.VehicleAdd(id=10, name="tank", max_health=1000)]
        )

    def test_parse_vehicle_update_team(self):
        raw = b"\x01\x05\x00\x02"  # flags=0x01, id=5, team=2
        result = parse_vehicle_update(Buffer(raw))
        assert len(result.vehicles) == 1
        assert result.vehicles[0].id == 5
        assert result.vehicles[0].team == 2

    def test_parse_vehicle_update_team_unsigned(self):
        raw = b"\x01\x05\x00\xc8"  # flags=0x01, id=5, team=0xC8
        result = parse_vehicle_update(Buffer(raw))
        assert result.vehicles[0].team == 200

    def test_parse_vehicle_update_position(self):
        raw = b"\x06\x0a\x00\x64\x00\xc8\x00\x2c\x01\x5a\x00"  # flags=0x06
        result = parse_vehicle_update(Buffer(raw))
        assert result.vehicles[0].position == prdemos.Position(100, 200, 300)
        assert result.vehicles[0].rotation == 90

    def test_parse_vehicle_destroyed(self):
        buf = Buffer(b"\x05\x00\x01\x03")
        result = parse_vehicle_destroyed(buf)
        assert result == prdemos.VehicleDestroyed(id=5, is_killer_known=True, killer=3)


class TestTeamParsers:
    def test_parse_fob_add(self):
        raw = b"\x01\x00\x00\x00\x02\x0a\x00\x14\x00\x1e\x00"
        result = parse_fob_add(Buffer(raw))
        assert result == prdemos.FobsAdd(
            fobs=[prdemos.FobAdd(id=1, team=2, position=prdemos.Position(10, 20, 30))]
        )

    def test_parse_fob_add_team_unsigned(self):
        raw = b"\x01\x00\x00\x00\xc8\x0a\x00\x14\x00\x1e\x00"
        result = parse_fob_add(Buffer(raw))
        assert result.fobs[0].team == 200

    def test_parse_fob_remove(self):
        raw = b"\x01\x00\x00\x00\x02\x00\x00\x00"
        result = parse_fob_remove(Buffer(raw))
        assert result == prdemos.FobsRemove(
            fobs=[prdemos.FobRemove(id=1), prdemos.FobRemove(id=2)]
        )

    def test_parse_rally_add(self):
        buf = Buffer(b"\x83\x01\x00\x02\x00\x03\x00")  # 0x83 = team 2, squad 3
        result = parse_rally_add(buf)
        assert result == prdemos.RalliesAdd(
            rallies=[
                prdemos.RallyAdd(prdemos.TeamSquad(2, 3), prdemos.Position(1, 2, 3))
            ]
        )

    def test_parse_rally_add_multi(self):
        # Two rallies packed: 0x83 = team 2 squad 3, 0x02 = team 1 squad 2
        buf = Buffer(b"\x83\x01\x00\x02\x00\x03\x00\x02\x04\x00\x05\x00\x06\x00")
        result = parse_rally_add(buf)
        assert result == prdemos.RalliesAdd(
            rallies=[
                prdemos.RallyAdd(prdemos.TeamSquad(2, 3), prdemos.Position(1, 2, 3)),
                prdemos.RallyAdd(prdemos.TeamSquad(1, 2), prdemos.Position(4, 5, 6)),
            ]
        )

    def test_parse_rally_remove(self):
        buf = Buffer(b"\x83")  # 0x83 = team 2, squad 3
        result = parse_rally_remove(buf)
        assert result == prdemos.RallyRemove(prdemos.TeamSquad(2, 3))

    def test_parse_squad_names(self):
        buf = Buffer(b"\x82Alpha\x00")  # 0x82 = team 2, squad 2
        result = parse_squad_names(buf)
        assert result == prdemos.SquadNames(
            names=[prdemos.SquadName(prdemos.TeamSquad(2, 2), "Alpha")]
        )

    def test_parse_sl_orders(self):
        raw = b"\x83\x05\x0a\x00\x14\x00\x1e\x00"  # 0x83 = team 2, squad 3
        result = parse_sl_orders(Buffer(raw))
        assert result == prdemos.SLOrders(
            orders=[
                prdemos.SLOrder(
                    prdemos.TeamSquad(2, 3), 5, prdemos.Position(10, 20, 30)
                )
            ]
        )

    def test_parse_sl_orders_no_order(self):
        raw = b"\x01\xff\x00\x00\x00\x00\x00\x00"  # order type -1 = no order
        result = parse_sl_orders(Buffer(raw))
        assert result.orders[0].order_type == -1

    def test_parse_tickets(self):
        buf = Buffer(b"\xe8\x03")
        result = parse_tickets_team1(buf)
        assert result == prdemos.Tickets(team=1, tickets=1000)


class TestObjectiveParsers:
    def test_parse_flag_list(self):
        raw = b"\x01\x00\x02\x0a\x00\x14\x00\x1e\x00\x32\x00"
        result = parse_flag_list(Buffer(raw))
        assert result == prdemos.FlagList(
            flags=[
                prdemos.Flag(
                    id=1, owner=2, position=prdemos.Position(10, 20, 30), radius=50
                )
            ]
        )

    def test_parse_flag_update(self):
        buf = Buffer(b"\x02\x00\x01")
        result = parse_flag_update(buf)
        assert result == prdemos.FlagUpdate(id=2, new_owner=1)

    def test_parse_cache_add(self):
        raw = b"\x05\x0a\x00\x14\x00\x1e\x00"
        result = parse_cache_add(Buffer(raw))
        assert result == prdemos.CachesAdd(
            caches=[prdemos.CacheAdd(id=5, position=prdemos.Position(10, 20, 30))]
        )

    def test_parse_cache_remove(self):
        result = parse_cache_remove(Buffer(b"\x05"))
        assert result == prdemos.CacheRemove(id=5)

    def test_parse_cache_reveal(self):
        result = parse_cache_reveal(Buffer(b"\x05\x06"))
        assert result == prdemos.CachesReveal(
            caches=[prdemos.CacheReveal(id=5), prdemos.CacheReveal(id=6)]
        )

    def test_parse_intel_change(self):
        buf = Buffer(b"\xfe")
        result = parse_intel_change(buf)
        assert result == prdemos.IntelChange(intel_count=-2)

    def test_parse_dod_list(self):
        raw = b"\x01\x00\x00\x01\x00\x00\x80\x3f\x00\x00\x00\x40"
        result = parse_dod_list(Buffer(raw))
        assert result.dods[0].team == 1
        assert result.dods[0].num_points == 1
        assert result.dods[0].points == [prdemos.DodPoint(x=1.0, z=2.0)]


class TestParse:
    def test_parse_fixture(self):
        fixture = Path(__file__).parent / "fixtures" / "small.PRdemo"
        data = zlib.decompress(fixture.read_bytes())
        msgs = list(prdemos.parse(data))
        assert len(msgs) == 50
        assert isinstance(msgs[0], prdemos.ServerDetails)
        assert msgs[0].map.name
        assert msgs[0].map_size == 4.0
