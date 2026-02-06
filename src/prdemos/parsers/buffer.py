"""Binary buffer for reading PRdemo data."""

import struct
from typing import NamedTuple


class Position(NamedTuple):
    x: int  # east/west
    y: int  # vertical (altitude)
    z: int  # north/south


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

    def read_position(self) -> Position:
        x = self.read_int16()
        y = self.read_int16()
        z = self.read_int16()
        return Position(x, y, z)

    def remaining(self) -> int:
        return len(self._data) - self._pos
