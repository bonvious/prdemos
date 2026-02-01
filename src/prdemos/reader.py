"""Message-level demo reader."""

from dataclasses import dataclass
from demo_analyzer.helpers import open_demo
from demo_analyzer.messages import type_to_serializer


@dataclass
class Message:
    type: str
    data: dict


def read(path: str, limit: int | None = None):
    """Yield parsed messages from a PRdemo file."""
    with open_demo(path) as demo:
        for i, msgview in enumerate(demo):
            if limit is not None and i >= limit:
                break
            try:
                serializer = type_to_serializer(msgview.type)
                msg = serializer(buffer=msgview)
                yield Message(type=msgview.type.name, data=msg.data)
            except KeyError:
                yield Message(type=msgview.type.name, data={})
