"""Message-level demo reader."""

import zlib

from prdemos.parser import parse
from prdemos.messages import Message


def read(path: str, limit: int | None = None) -> Message:
    """Yield parsed messages from a PRdemo file."""
    with open(path, "rb") as f:
        data = zlib.decompress(f.read())
    for i, msg in enumerate(parse(data)):
        if limit is not None and i >= limit:
            break
        yield msg
