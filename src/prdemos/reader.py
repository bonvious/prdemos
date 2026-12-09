"""Message-level demo reader."""

import zlib
from pathlib import Path

from prdemos.messages import Message
from prdemos.parser import parse


def read(path: str, limit: int | None = None) -> Message:
    """Yield parsed messages from a PRdemo file."""
    data = zlib.decompress(Path(path).read_bytes())
    for i, msg in enumerate(parse(data)):
        if limit is not None and i >= limit:
            break
        yield msg
