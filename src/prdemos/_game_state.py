"""Game state of a round, advanced one frame at a time.

A frame, as in film, is the state at a moment: `GameState.frame` counts the
`Ticks` messages seen, and frame 0 is the setup burst before the first one.
Each step of `advance()` applies the messages between two `Ticks`. The tracker
writes events the moment the game fires them and state as diffs once per update
interval, so state is only consistent between steps (see docs/tickets.md,
Tracker timing).
"""

from collections.abc import Iterable, Iterator

from prdemos._messages import TICKS_UNIT_SECONDS, Message, Ticks


class GameState:
    """The state of a round as of the current frame.

    `advance()` walks the demo forward and applies each step's messages,
    so the state is consistent between steps. No seeking. State is added
    as consumers need it; the ticket ledger brings players, vehicles and
    flags first.
    """

    def __init__(self, messages: Iterable[Message]) -> None:
        self._messages = messages
        self._elapsed_ticks = 0  # sum of Ticks.ticks so far
        self.frame = 0  # number of Ticks messages seen
        self.time = 0.0  # seconds since the first message of the demo

    def advance(self) -> Iterator[tuple[Message, ...]]:
        """Yield each step's messages, the closing Ticks excluded.

        When a step is yielded, the state is already updated by its
        messages and `frame` and `time` are the moment they belong to.
        The setup step comes first.
        """
        pending: list[Message] = []
        for msg in self._messages:
            if isinstance(msg, Ticks):
                yield tuple(pending)
                pending = []
                self.frame += 1
                self._elapsed_ticks += msg.ticks
                self.time = self._elapsed_ticks * TICKS_UNIT_SECONDS
            else:
                pending.append(msg)
        yield tuple(pending)
