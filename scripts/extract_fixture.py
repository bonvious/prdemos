"""Extract first N messages from a PRdemo file into a small fixture.

PRdemo files are zlib-compressed binary streams.
Each message is: 2 bytes (little-endian length) + length bytes (payload).
First byte of payload is the message type.

This script:
1. Decompresses the full demo
2. Walks through messages by reading the 2-byte length prefix
3. Stops after N messages
4. Re-compresses the slice and saves it
"""

import argparse
import zlib
from pathlib import Path

DST = Path(__file__).parent.parent / "tests" / "fixtures" / "small.PRdemo"
N_MESSAGES = 50

parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
parser.add_argument("src", type=Path, help="path to the full .PRdemo file")
args = parser.parse_args()

data = zlib.decompress(args.src.read_bytes())

pos = 0
msg_count = 0
while msg_count < N_MESSAGES and pos < len(data):
    length = int.from_bytes(data[pos : pos + 2], "little")
    pos += 2 + length
    msg_count += 1

DST.parent.mkdir(parents=True, exist_ok=True)
DST.write_bytes(zlib.compress(data[:pos]))

print(f"Extracted {msg_count} messages")
print(f"Raw: {pos} bytes, Compressed: {DST.stat().st_size} bytes")
print(f"Saved to: {DST}")
