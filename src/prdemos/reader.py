"""Message-level demo reader."""

from prdemos.parser import read as parse_read


def read(path: str, limit: int | None = None):
    """Yield parsed messages from a PRdemo file."""
    for i, msg in enumerate(parse_read(path)):
        if limit is not None and i >= limit:
            break
        yield msg
