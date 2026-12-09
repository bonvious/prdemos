"""Message-level demo reader."""

import zlib
from collections.abc import Iterator
from pathlib import Path

from prdemos._messages import Message
from prdemos._parser import parse


def read(path: str | Path, limit: int | None = None) -> Iterator[Message]:
    """Yield parsed messages from a PRdemo file."""
    data = zlib.decompress(Path(path).read_bytes())
    for i, msg in enumerate(parse(data)):
        if limit is not None and i >= limit:
            break
        yield msg
