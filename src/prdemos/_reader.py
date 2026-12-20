"""Message-level demo reader."""

import zlib
from collections.abc import Iterator
from pathlib import Path

from prdemos._messages import Message
from prdemos._parser import DemoError, parse


def read(path: str | Path, limit: int | None = None) -> Iterator[Message]:
    """Yield parsed messages from a PRdemo file.

    A damaged file, such as a demo cut off by a server crash, yields every
    whole message before the damage, then raises DemoError. A partial last
    message is dropped.
    """
    raw = Path(path).read_bytes()
    decompressor = zlib.decompressobj()
    try:
        # One call returns all a cut-off stream holds, where zlib.decompress raises.
        data = decompressor.decompress(raw)
    except zlib.error as e:
        msg = f"not a valid zlib stream: {e}"
        raise DemoError(msg) from e
    cut = None
    if not decompressor.eof:
        cut = f"cut off at byte {len(raw)}, before the zlib stream's end"
    count = 0
    try:
        for message in parse(data):
            if limit is not None and count >= limit:
                return
            yield message
            count += 1
    except DemoError as e:
        # A cut also leaves a partial message: name the cause, not the symptom.
        if cut is not None:
            raise DemoError(cut) from e
        raise
    if cut is not None:
        raise DemoError(cut)
