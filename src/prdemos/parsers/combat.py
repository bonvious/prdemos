"""Combat-related messages: Kill, Revive, Chat."""

from dataclasses import dataclass

from .buffer import Buffer


@dataclass(slots=True)
class Kill:
    attacker: int
    victim: int
    weapon: str


@dataclass(slots=True)
class Revive:
    medic: int
    patient: int


@dataclass(slots=True)
class Chat:
    channel: int
    player_id: int
    message: str


def parse_kill(buf: Buffer) -> Kill:
    return Kill(buf.read_uint8(), buf.read_uint8(), buf.read_string())


def parse_revive(buf: Buffer) -> Revive:
    return Revive(buf.read_uint8(), buf.read_uint8())


def parse_chat(buf: Buffer) -> Chat:
    return Chat(buf.read_uint8(), buf.read_uint8(), buf.read_string())
