"""Message types for PR demo events."""

from dataclasses import dataclass
from typing import TypedDict


@dataclass
class Message:
    type: str
    data: dict


class KillData(TypedDict):
    attacker: int
    victim: int
    weapon: str


class ReviveData(TypedDict):
    medic: int
    patient: int
