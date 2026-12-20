"""Tests for native binary parser."""

import struct
import zlib
from pathlib import Path

import pytest

import prdemos as prd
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
    parse_projectile_add,
    parse_projectile_remove,
    parse_projectile_update,
    parse_rally_add,
    parse_rally_remove,
    parse_revive,
    parse_roundend,
    parse_server_details,
    parse_sl_orders,
    parse_squad_name,
    parse_tickets_team1,
    parse_tickets_team2,
    parse_ticks,
    parse_vehicle_add,
    parse_vehicle_destroyed,
    parse_vehicle_update,
)


def message_bytes(type_byte: int, payload: bytes = b"") -> bytes:
    """Build one protocol message: [uint16 length][type byte][payload]."""
    msg = bytes([type_byte]) + payload
    return struct.pack("<H", len(msg)) + msg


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
        assert pos == prd.Position(1, 2, 3)
        assert pos.x == 1
        assert pos.y == 2
        assert pos.z == 3

    def test_read_team_squad(self):
        buf = Buffer(b"\x02\x83\x80")
        assert buf.read_team_squad() == prd.TeamSquad(team=1, squad=2)
        assert buf.read_team_squad() == prd.TeamSquad(team=2, squad=3)
        assert buf.read_team_squad() == prd.TeamSquad(team=2, squad=0)

    def test_read_squad_and_leader(self):
        buf = Buffer(b"\x02\x83\x80")
        assert buf.read_squad_and_leader() == (2, False)
        assert buf.read_squad_and_leader() == (3, True)
        assert buf.read_squad_and_leader() == (0, True)  # commander

    def test_remaining(self):
        buf = Buffer(b"\x01\x02\x03")
        buf.read(1)
        assert buf.remaining() == 2


class TestParseMessages:
    def test_parse_messages_yields_type_and_payload(self):
        raw = message_bytes(0xF1, b"\x03")
        msgs = list(parse_messages(raw))
        assert msgs == [(0, 0xF1, b"\x03")]

    def test_parse_messages_multiple(self):
        kill_payload = b"\x01\x02ak\x00"
        raw = message_bytes(0x50, kill_payload) + message_bytes(0x50, kill_payload)
        msgs = list(parse_messages(raw))
        assert len(msgs) == 2

    def test_parse_messages_empty_payload(self):
        raw = message_bytes(0xF0)
        msgs = list(parse_messages(raw))
        assert msgs == [(0, 0xF0, b"")]


class TestDamage:
    KILL = b"\x01\x02ak\x00"

    def test_data_ending_mid_message_raises_after_whole_messages(self):
        raw = message_bytes(0xF1, b"\x01") + message_bytes(0x50, self.KILL)
        msgs = []
        with pytest.raises(prd.DemoError, match="mid-message at byte 4"):
            msgs.extend(prd.parse(raw[:-2]))
        assert msgs == [prd.Ticks(ticks=1)]

    def test_body_its_parser_cannot_read_raises(self):
        raw = message_bytes(0x50, self.KILL[:-1])
        with pytest.raises(prd.DemoError, match="malformed message 0x50 at byte 0"):
            list(prd.parse(raw))

    def test_body_with_bytes_left_over_raises_before_yielding_it(self):
        # How a desync shows: a frame boundary in the wrong place.
        raw = message_bytes(0xF1, b"\x01") + message_bytes(0x50, self.KILL + b"\x07")
        msgs = []
        with pytest.raises(prd.DemoError, match="6-byte body, its parser read 5"):
            msgs.extend(prd.parse(raw))
        assert msgs == [prd.Ticks(ticks=1)]


class TestServerDetails:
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
        assert result.map == prd.MapInfo(
            name="kashan_desert", gamemode="gpm_cq", layer=64
        )
        assert result.opfor_team == "USA"
        assert result.blufor_team == "MEC"
        assert result.start_time == 2**31
        assert result.tickets1 == 1000
        assert result.tickets2 == 2000


class TestDodList:
    def test_parse_dod_list(self):
        raw = b"\x01\x00\x00\x01\x00\x00\x80\x3f\x00\x00\x00\x40"
        result = parse_dod_list(Buffer(raw))
        assert result.dods[0].team == 1
        assert result.dods[0].num_points == 1
        assert result.dods[0].points == [prd.DodPoint(x=1.0, z=2.0)]


class TestPlayerUpdate:
    def test_parse_player_update_minimal(self):
        raw = b"\x01\x00\x05\x02"  # flags=0x0001, id=5, team=2
        result = parse_player_update(Buffer(raw))
        assert len(result.players) == 1
        assert result.players[0].id == 5
        assert result.players[0].team == 2

    def test_parse_player_update_squad_leader(self):
        raw = b"\x02\x00\x05\x83"  # flags=0x0002, id=5, squad byte 0x83
        player = parse_player_update(Buffer(raw)).players[0]
        assert player.squad == 3
        assert player.is_squad_leader is True
        assert player.team is None

    def test_parse_player_update_position(self):
        raw = b"\x00\x60\x03\x64\x00\xc8\x00\x2c\x01\x2d\x00"  # flags=0x6000, id=3
        result = parse_player_update(Buffer(raw))
        assert result.players[0].position == prd.Position(100, 200, 300)
        assert result.players[0].rotation == 45

    def test_parse_player_update_vehicle_with_seat(self):
        raw = b"\x04\x00\x07\x0a\x00driver\x00\x00"
        result = parse_player_update(Buffer(raw))
        assert result.players[0].vehicle == prd.PlayerVehicle(
            id=10, seat_name="driver", seat_number=0
        )

    def test_parse_player_update_team_and_seat_unsigned(self):
        raw = b"\x05\x00\x07\xc8\x0a\x00driver\x00\xc8"  # flags=team|vehicle
        player = parse_player_update(Buffer(raw)).players[0]
        assert player.team == 200
        assert player.vehicle == prd.PlayerVehicle(
            id=10, seat_name="driver", seat_number=200
        )

    def test_parse_player_update_vehicle_negative_id(self):
        raw = b"\x04\x00\x07\xff\xff"
        result = parse_player_update(Buffer(raw))
        assert result.players[0].vehicle == prd.PlayerVehicle(id=-1)


class TestPlayerAdd:
    def test_parse_player_add(self):
        raw = b"\x01A\x00\x00\x00\x02B\x00\x00\x00"
        result = parse_player_add(Buffer(raw))
        assert result == prd.PlayerAdd(
            players=[
                prd.PlayerAddRecord(id=1, ign="A", hash="", ip=""),
                prd.PlayerAddRecord(id=2, ign="B", hash="", ip=""),
            ]
        )


class TestPlayerRemove:
    def test_parse_player_remove(self):
        buf = Buffer(b"\x05")
        result = parse_player_remove(buf)
        assert result == prd.PlayerRemove(id=5)


class TestVehicleUpdate:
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
        assert result.vehicles[0].position == prd.Position(100, 200, 300)
        assert result.vehicles[0].rotation == 90


class TestVehicleAdd:
    def test_parse_vehicle_add(self):
        raw = b"\x0a\x00tank\x00\xe8\x03"
        result = parse_vehicle_add(Buffer(raw))
        assert result == prd.VehicleAdd(id=10, name="tank", max_health=1000)


class TestVehicleDestroyed:
    def test_parse_vehicle_destroyed(self):
        buf = Buffer(b"\x05\x00\x01\x03")
        result = parse_vehicle_destroyed(buf)
        assert result == prd.VehicleDestroyed(id=5, is_killer_known=True, killer=3)


class TestFobAdd:
    def test_parse_fob_add(self):
        raw = b"\x01\x00\x00\x00\x02\x0a\x00\x14\x00\x1e\x00"
        result = parse_fob_add(Buffer(raw))
        assert result == prd.FobAdd(id=1, team=2, position=prd.Position(10, 20, 30))

    def test_parse_fob_add_team_unsigned(self):
        raw = b"\x01\x00\x00\x00\xc8\x0a\x00\x14\x00\x1e\x00"
        result = parse_fob_add(Buffer(raw))
        assert result.team == 200


class TestFobRemove:
    def test_parse_fob_remove(self):
        raw = b"\x01\x00\x00\x00"
        result = parse_fob_remove(Buffer(raw))
        assert result == prd.FobRemove(id=1)


class TestFlagUpdate:
    def test_parse_flag_update(self):
        buf = Buffer(b"\x02\x00\x01")
        result = parse_flag_update(buf)
        assert result == prd.FlagUpdate(id=2, new_owner=1)


class TestFlagList:
    def test_parse_flag_list(self):
        raw = b"\x01\x00\x02\x0a\x00\x14\x00\x1e\x00\x32\x00"
        result = parse_flag_list(Buffer(raw))
        assert result == prd.FlagList(
            flags=[
                prd.FlagListRecord(
                    id=1, owner=2, position=prd.Position(10, 20, 30), radius=50
                )
            ]
        )


class TestKill:
    def test_parse_kill(self):
        buf = Buffer(b"\x01\x02ak47\x00")
        result = parse_kill(buf)
        assert result == prd.Kill(attacker=1, victim=2, weapon="ak47")


class TestChat:
    def test_parse_chat(self):
        buf = Buffer(b"\x10\x03hey\x00")
        result = parse_chat(buf)
        assert result == prd.Chat(channel=16, player_id=3, message="hey")


class TestTickets:
    def test_parse_tickets_team1(self):
        result = parse_tickets_team1(Buffer(b"\xe8\x03"))
        assert result == prd.TicketsTeam1(tickets=1000)
        assert result.team == 1

    def test_parse_tickets_team2(self):
        result = parse_tickets_team2(Buffer(b"\xe8\x03"))
        assert result == prd.TicketsTeam2(tickets=1000)
        assert result.team == 2

    def test_tickets_base_pattern_matches_both_teams(self):
        seen = []
        for msg in prd.parse(
            message_bytes(0x52, b"\xc8\x00") + message_bytes(0x53, b"\x64\x00")
        ):
            match msg:
                case prd.Tickets(team=t, tickets=n):
                    seen.append((t, n))
        assert seen == [(1, 200), (2, 100)]


class TestRallyAdd:
    def test_parse_rally_add(self):
        buf = Buffer(b"\x83\x01\x00\x02\x00\x03\x00")  # 0x83 = team 2, squad 3
        result = parse_rally_add(buf)
        assert result == prd.RallyAdd(prd.TeamSquad(2, 3), prd.Position(1, 2, 3))


class TestRallyRemove:
    def test_parse_rally_remove(self):
        buf = Buffer(b"\x83")  # 0x83 = team 2, squad 3
        result = parse_rally_remove(buf)
        assert result == prd.RallyRemove(prd.TeamSquad(2, 3))


class TestCacheAdd:
    def test_parse_cache_add(self):
        raw = b"\x05\x0a\x00\x14\x00\x1e\x00"
        result = parse_cache_add(Buffer(raw))
        assert result == prd.CacheAdd(
            caches=[prd.CacheAddRecord(id=5, position=prd.Position(10, 20, 30))]
        )


class TestCacheRemove:
    def test_parse_cache_remove(self):
        result = parse_cache_remove(Buffer(b"\x05"))
        assert result == prd.CacheRemove(id=5)


class TestCacheReveal:
    def test_parse_cache_reveal(self):
        result = parse_cache_reveal(Buffer(b"\x05\x06"))
        assert result == prd.CacheReveal(
            caches=[prd.CacheRevealRecord(id=5), prd.CacheRevealRecord(id=6)]
        )


class TestIntelChange:
    def test_parse_intel_change(self):
        buf = Buffer(b"\xfe")
        result = parse_intel_change(buf)
        assert result == prd.IntelChange(intel_count=-2)


class TestProjectileUpdate:
    def test_parse_projectile_update(self):
        raw = b"\x07\x00\x2d\x00\x0a\x00\x14\x00\x1e\x00"
        result = parse_projectile_update(Buffer(raw))
        assert result == prd.ProjectileUpdate(
            projectiles=[
                prd.ProjectileUpdateRecord(
                    id=7, rotation=45, position=prd.Position(10, 20, 30)
                )
            ]
        )


class TestProjectileAdd:
    def test_parse_projectile_add(self):
        raw = b"\x07\x00\x03\x01rocket\x00\x2d\x00\x0a\x00\x14\x00\x1e\x00"
        result = parse_projectile_add(Buffer(raw))
        assert result == prd.ProjectileAdd(
            id=7,
            player_id=3,
            type=1,
            template_name="rocket",
            rotation=45,
            position=prd.Position(10, 20, 30),
        )


class TestProjectileRemove:
    def test_parse_projectile_remove(self):
        result = parse_projectile_remove(Buffer(b"\x07\x00"))
        assert result == prd.ProjectileRemove(id=7)


class TestRevive:
    def test_parse_revive(self):
        buf = Buffer(b"\x03\x07")
        result = parse_revive(buf)
        assert result == prd.Revive(medic=3, patient=7)


class TestKitAllocated:
    def test_parse_kit_allocated(self):
        buf = Buffer(b"\x02rifleman\x00")
        result = parse_kit_allocated(buf)
        assert result == prd.KitAllocated(player_id=2, kit_name="rifleman")


class TestSquadName:
    def test_parse_squad_name(self):
        buf = Buffer(b"\x82Alpha\x00")  # 0x82 = team 2, squad 2
        result = parse_squad_name(buf)
        assert result == prd.SquadName(prd.TeamSquad(2, 2), "Alpha")


class TestSLOrders:
    def test_parse_sl_orders(self):
        raw = b"\x83\x05\x0a\x00\x14\x00\x1e\x00"  # 0x83 = team 2, squad 3
        result = parse_sl_orders(Buffer(raw))
        assert result == prd.SLOrders(
            orders=[
                prd.SLOrdersRecord(prd.TeamSquad(2, 3), 5, prd.Position(10, 20, 30))
            ]
        )

    def test_parse_sl_orders_no_order(self):
        raw = b"\x01\xff\x00\x00\x00\x00\x00\x00"  # order type -1 = no order
        result = parse_sl_orders(Buffer(raw))
        assert result.orders[0].order_type == -1


class TestRoundEnd:
    def test_parse_roundend(self):
        buf = Buffer(b"")
        result = parse_roundend(buf)
        assert result == prd.RoundEnd()


class TestTicks:
    def test_parse_ticks(self):
        buf = Buffer(b"\x03")
        result = parse_ticks(buf)
        assert result == prd.Ticks(ticks=3)


class TestSingleEntrySplit:
    """Best-effort fallback: extra entries in a single-entry type split."""

    def test_one_entry_yields_one_message(self):
        raw = message_bytes(0x31, b"\x01\x00\x00\x00")
        assert list(prd.parse(raw)) == [prd.FobRemove(id=1)]

    def test_two_entries_yield_two_messages(self):
        # 0x83 = team 2 squad 3, 0x02 = team 1 squad 2
        raw = message_bytes(
            0x60, b"\x83\x01\x00\x02\x00\x03\x00\x02\x04\x00\x05\x00\x06\x00"
        )
        assert list(prd.parse(raw)) == [
            prd.RallyAdd(prd.TeamSquad(2, 3), prd.Position(1, 2, 3)),
            prd.RallyAdd(prd.TeamSquad(1, 2), prd.Position(4, 5, 6)),
        ]

    def test_split_keeps_message_order(self):
        raw = (
            message_bytes(0x92, b"\x01\x00\x02\x00")
            + message_bytes(0xF1, b"\x01")
            + message_bytes(0x92, b"\x03\x00")
        )
        assert list(prd.parse(raw)) == [
            prd.ProjectileRemove(id=1),
            prd.ProjectileRemove(id=2),
            prd.Ticks(ticks=1),
            prd.ProjectileRemove(id=3),
        ]


class TestParse:
    def test_parse_fixture(self):
        fixture = Path(__file__).parent / "fixtures" / "small.PRdemo"
        data = zlib.decompress(fixture.read_bytes())
        msgs = list(prd.parse(data))
        assert len(msgs) == 50
        assert isinstance(msgs[0], prd.ServerDetails)
        assert msgs[0].map.name
        assert msgs[0].map_size == 4.0
