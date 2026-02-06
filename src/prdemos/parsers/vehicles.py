"""Vehicle-related messages."""

import struct
from dataclasses import dataclass

from .buffer import Buffer, Position


@dataclass(slots=True)
class VehicleAdd:
    id: int
    name: str
    max_health: int


@dataclass(slots=True)
class VehiclesAdd:
    vehicles: list[VehicleAdd]


@dataclass(slots=True)
class VehicleUpdate:
    id: int
    team: int | None = None
    position: Position | None = None
    rotation: int | None = None
    health: int | None = None


@dataclass(slots=True)
class VehiclesUpdate:
    vehicles: list[VehicleUpdate]


@dataclass(slots=True)
class VehicleDestroyed:
    id: int
    is_killer_known: bool
    killer: int


def parse_vehicle_add(buf: Buffer) -> VehiclesAdd:
    vehicles = []
    while buf.remaining() > 0:
        vehicles.append(VehicleAdd(
            id=buf.read_int16(),
            name=buf.read_string(),
            max_health=buf.read_uint16(),
        ))
    return VehiclesAdd(vehicles)


def parse_vehicle_update(buf: Buffer) -> VehiclesUpdate:
    vehicles = []
    try:
        while buf.remaining() >= 3:
            flags = buf.read_uint8()
            vehicle = VehicleUpdate(id=buf.read_int16())
            if flags & 0x01:
                vehicle.team = buf.read_int8()
            if flags & 0x02:
                vehicle.position = buf.read_position()
            if flags & 0x04:
                vehicle.rotation = buf.read_int16()
            if flags & 0x08:
                vehicle.health = buf.read_int8()
            vehicles.append(vehicle)
    except (struct.error, IndexError):
        pass
    return VehiclesUpdate(vehicles)


def parse_vehicle_destroyed(buf: Buffer) -> VehicleDestroyed:
    return VehicleDestroyed(
        id=buf.read_int16(),
        is_killer_known=buf.read_bool(),
        killer=buf.read_uint8(),
    )
