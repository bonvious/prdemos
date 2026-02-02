"""Message types for PR demo events."""

from dataclasses import dataclass


@dataclass
class Message:
    type: str
    data: dict


@dataclass
class KillMessage(Message):
    attacker: int = 0
    victim: int = 0
    weapon: str = ""

    def __init__(self, attacker: int, victim: int, weapon: str = ""):
        self.type = "KILL"
        self.data = {"attacker": attacker, "victim": victim, "weapon": weapon}
        self.attacker = attacker
        self.victim = victim
        self.weapon = weapon
