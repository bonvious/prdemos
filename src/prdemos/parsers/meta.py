"""Meta messages: ServerDetails, Ticks, RoundEnd."""

from dataclasses import dataclass

from .buffer import Buffer


@dataclass(slots=True)
class MapInfo:
    name: str
    gamemode: str
    layer: int


@dataclass(slots=True)
class ServerDetails:
    version: int
    demo_time_per_tick: float
    ip_port: str
    server_name: str
    max_players: int
    round_length: int
    briefing_time: int
    map: MapInfo
    blufor_team: str
    opfor_team: str
    start_time: int
    tickets1: int
    tickets2: int


@dataclass(slots=True)
class Ticks:
    ticks: int


@dataclass(slots=True)
class RoundEnd:
    pass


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
        blufor_team=buf.read_string(),
        opfor_team=buf.read_string(),
        start_time=buf.read_int32(),
        tickets1=buf.read_uint16(),
        tickets2=buf.read_uint16(),
    )


def parse_ticks(buf: Buffer) -> Ticks:
    return Ticks(buf.read_uint8())


def parse_roundend(buf: Buffer) -> RoundEnd:
    return RoundEnd()
