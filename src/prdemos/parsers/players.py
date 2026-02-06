"""Player-related messages."""

import struct
from dataclasses import dataclass

from .buffer import Buffer, Position


@dataclass(slots=True)
class PlayerAdd:
    id: int
    ign: str
    hash: str
    ip: str


@dataclass(slots=True)
class PlayersAdd:
    players: list[PlayerAdd]


@dataclass(slots=True)
class PlayerRemove:
    id: int


@dataclass(slots=True)
class PlayerVehicle:
    id: int
    seat_name: str | None = None
    seat_number: int | None = None


@dataclass(slots=True)
class PlayerUpdate:
    id: int
    team: int | None = None
    squad: int | None = None
    vehicle: PlayerVehicle | None = None
    health: int | None = None
    score: int | None = None
    teamwork_score: int | None = None
    kills: int | None = None
    teamkills: int | None = None
    deaths: int | None = None
    ping: int | None = None
    is_alive: bool | None = None
    is_joining: bool | None = None
    position: Position | None = None
    rotation: int | None = None
    kit_name: str | None = None


@dataclass(slots=True)
class PlayersUpdate:
    players: list[PlayerUpdate]


@dataclass(slots=True)
class KitAllocated:
    player_id: int
    kit_name: str


def parse_player_add(buf: Buffer) -> PlayersAdd:
    players = []
    while buf.remaining() > 0:
        players.append(PlayerAdd(
            id=buf.read_uint8(),
            ign=buf.read_string(),
            hash=buf.read_string(),
            ip=buf.read_string(),
        ))
    return PlayersAdd(players)


def parse_player_remove(buf: Buffer) -> PlayerRemove:
    return PlayerRemove(buf.read_uint8())


def parse_player_update(buf: Buffer) -> PlayersUpdate:
    players = []
    try:
        while buf.remaining() >= 3:
            flags = buf.read_uint16()
            player = PlayerUpdate(id=buf.read_uint8())
            if flags & 0x0001:
                player.team = buf.read_int8()
            if flags & 0x0002:
                player.squad = buf.read_uint8()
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
            if flags & 0x0080:
                player.teamkills = buf.read_int16()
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


def parse_kit_allocated(buf: Buffer) -> KitAllocated:
    return KitAllocated(buf.read_uint8(), buf.read_string())
