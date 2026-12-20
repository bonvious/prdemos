"""Message-level demo reader."""

import zlib
from collections.abc import Iterator
from pathlib import Path

from prdemos._messages import Message
from prdemos._parser import DemoError, parse


def read(path: str | Path, limit: int | None = None) -> Iterator[Message]:
    """Yield the messages of a PRdemo file, in file order.

    `path` is a `str` or `Path`. `limit` stops after that many messages, None reads to
    the end. It counts yielded messages, not protocol messages, so it can fall between
    the messages one protocol message splits into (see `parse`).

    The whole file is read and decompressed when iteration starts, so memory use follows
    the demo's decompressed size. Messages are parsed one at a time as the caller loops,
    so stopping early skips parsing the rest.

    A damaged file, such as a demo cut off by a server crash, yields every whole message
    before the damage, then raises `DemoError`. A partial last message is dropped. An
    intact demo without `RoundEnd` is not an error: that is how a round the server
    didn't finish looks.

    ```python
    messages = []
    try:
        messages.extend(prd.read("tracker.PRdemo"))
    except prd.DemoError as e:
        print(f"damaged, kept {len(messages)} messages: {e}")
    ```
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
