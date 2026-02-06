"""Objective-related messages: Flags, Caches, Intel."""

from dataclasses import dataclass

from .buffer import Buffer, Position


@dataclass(slots=True)
class Flag:
    id: int
    owner: int
    position: Position
    radius: int


@dataclass(slots=True)
class FlagList:
    flags: list[Flag]


@dataclass(slots=True)
class FlagUpdate:
    id: int
    new_owner: int


@dataclass(slots=True)
class CacheAdd:
    id: int
    position: Position


@dataclass(slots=True)
class CachesAdd:
    caches: list[CacheAdd]


@dataclass(slots=True)
class CacheRemove:
    id: int


@dataclass(slots=True)
class CacheReveal:
    id: int


@dataclass(slots=True)
class CachesReveal:
    caches: list[CacheReveal]


@dataclass(slots=True)
class IntelChange:
    intel_count: int


@dataclass(slots=True)
class DodPoint:
    x: float
    z: float


@dataclass(slots=True)
class DodList:
    team: int
    inverted: int
    dod_type: int
    num_points: int
    points: list[DodPoint]


def parse_flag_list(buf: Buffer) -> FlagList:
    flags = []
    while buf.remaining() > 0:
        flags.append(Flag(
            id=buf.read_int16(),
            owner=buf.read_uint8(),
            position=buf.read_position(),
            radius=buf.read_uint16(),
        ))
    return FlagList(flags)


def parse_flag_update(buf: Buffer) -> FlagUpdate:
    return FlagUpdate(buf.read_int16(), buf.read_uint8())


def parse_cache_add(buf: Buffer) -> CachesAdd:
    caches = []
    while buf.remaining() > 0:
        caches.append(CacheAdd(
            id=buf.read_uint8(),
            position=buf.read_position(),
        ))
    return CachesAdd(caches)


def parse_cache_remove(buf: Buffer) -> CacheRemove:
    return CacheRemove(buf.read_uint8())


def parse_cache_reveal(buf: Buffer) -> CachesReveal:
    caches = []
    while buf.remaining() > 0:
        caches.append(CacheReveal(id=buf.read_uint8()))
    return CachesReveal(caches)


def parse_intel_change(buf: Buffer) -> IntelChange:
    return IntelChange(buf.read_int8())


def parse_dod_list(buf: Buffer) -> DodList:
    team = buf.read_uint8()
    inverted = buf.read_uint8()
    dod_type = buf.read_uint8()
    num_points = buf.read_uint8()
    points = []
    for _ in range(num_points):
        points.append(DodPoint(buf.read_float(), buf.read_float()))
    return DodList(team, inverted, dod_type, num_points, points)
