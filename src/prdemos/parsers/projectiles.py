"""Projectile-related messages."""

import struct
from dataclasses import dataclass

from .buffer import Buffer, Position


@dataclass(slots=True)
class ProjAdd:
    id: int
    player_id: int
    type: int
    template_name: str
    rotation: int
    position: Position


@dataclass(slots=True)
class ProjsAdd:
    projs: list[ProjAdd]


@dataclass(slots=True)
class ProjUpdate:
    id: int
    rotation: int
    position: Position


@dataclass(slots=True)
class ProjsUpdate:
    projs: list[ProjUpdate]


@dataclass(slots=True)
class ProjRemove:
    id: int


@dataclass(slots=True)
class ProjsRemove:
    projs: list[ProjRemove]


def parse_proj_add(buf: Buffer) -> ProjsAdd:
    projs = []
    try:
        while buf.remaining() > 0:
            projs.append(ProjAdd(
                id=buf.read_uint16(),
                player_id=buf.read_uint8(),
                type=buf.read_uint8(),
                template_name=buf.read_string(),
                rotation=buf.read_int16(),
                position=buf.read_position(),
            ))
    except (struct.error, IndexError, ValueError):
        pass
    return ProjsAdd(projs)


def parse_proj_update(buf: Buffer) -> ProjsUpdate:
    projs = []
    try:
        while buf.remaining() >= 10:
            projs.append(ProjUpdate(
                id=buf.read_uint16(),
                rotation=buf.read_int16(),
                position=buf.read_position(),
            ))
    except (struct.error, IndexError):
        pass
    return ProjsUpdate(projs)


def parse_proj_remove(buf: Buffer) -> ProjsRemove:
    projs = []
    while buf.remaining() >= 2:
        projs.append(ProjRemove(id=buf.read_uint16()))
    return ProjsRemove(projs)
