"""Message builders shared by the game state and ledger tests."""

from prdemos._messages import (
    MapInfo,
    PlayerAdd,
    PlayerAddRecord,
    PlayerUpdate,
    PlayerUpdateRecord,
    PlayerVehicle,
    ServerDetails,
    VehicleAdd,
)


def server_details(
    tickets1: int = 300,
    tickets2: int = 200,
    gamemode: str = "gpm_cq",
    map_name: str = "test_map",
) -> ServerDetails:
    return ServerDetails(
        version=1,
        demo_time_per_tick=0.3,
        ip_port="",
        server_name="",
        max_players=100,
        round_length=14400,
        briefing_time=0,
        map=MapInfo(name=map_name, gamemode=gamemode, layer=64),
        blufor_team="blu",
        opfor_team="red",
        start_time=0,
        tickets1=tickets1,
        tickets2=tickets2,
        map_size=None,
    )


def joins(slot: int, name: str) -> PlayerAdd:
    return PlayerAdd(players=[PlayerAddRecord(id=slot, ign=name, hash="h", ip="")])


def enters(slot: int, vid: int, seat: int, name: str = "seat") -> PlayerUpdate:
    vehicle = PlayerVehicle(id=vid, seat_number=seat, seat_name=name)
    return PlayerUpdate(players=[PlayerUpdateRecord(id=slot, vehicle=vehicle)])


def gets_out(slot: int) -> PlayerUpdate:
    return PlayerUpdate(
        players=[PlayerUpdateRecord(id=slot, vehicle=PlayerVehicle(id=-1))]
    )


TANK = VehicleAdd(id=7, name="US_TNK_M1A2", max_health=1000)
