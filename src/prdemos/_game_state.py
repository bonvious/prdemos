"""Frame-based game state over a message stream.

A frame is every message between two `Ticks` messages. Frame 0 holds the
setup burst before the first `Ticks`. The tracker writes events the moment the
game fires them and state as diffs once per update interval, so state is only
consistent at frame boundaries (see docs/tickets.md, Tracker timing).
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from prdemos._messages import TICKS_UNIT_SECONDS, Message, Ticks


@dataclass(frozen=True, slots=True, kw_only=True)
class Frame:
    index: int  # number of Ticks messages seen before this frame
    time: float  # seconds since the first message of the demo
    messages: tuple[Message, ...]  # in demo order, the closing Ticks excluded


class GameState:
    """The state of a round as of the last frame yielded.

    `frames()` walks the demo forward one frame at a time and applies
    each frame's messages, so the state is consistent between frames.
    No seeking. State is added as consumers need it; the ticket
    ledger brings players, vehicles and flags first.
    """

    def __init__(self, messages: Iterable[Message]) -> None:
        self._messages = messages

    def frames(self) -> Iterator[Frame]:
        """Yield every frame of the stream in order, the setup frame first."""
        index = 0
        elapsed_ticks = 0
        pending: list[Message] = []
        for msg in self._messages:
            if isinstance(msg, Ticks):
                yield Frame(
                    index=index,
                    time=elapsed_ticks * TICKS_UNIT_SECONDS,
                    messages=tuple(pending),
                )
                index += 1
                elapsed_ticks += msg.ticks
                pending = []
            else:
                pending.append(msg)
        yield Frame(
            index=index,
            time=elapsed_ticks * TICKS_UNIT_SECONDS,
            messages=tuple(pending),
        )
