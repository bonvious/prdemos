# parser

## parse

```python
prd.parse(data)
```

Parses an already decompressed demo and yields its messages in order, one typed object per protocol message. `prd.read()` is this plus reading and decompressing the file, and it reports damage to the compressed data too.

```python
import zlib
import prdemos as prd

data = zlib.decompress(open("tracker.PRdemo", "rb").read())
for msg in prd.parse(data):
    print(msg)
```

## Wire format

The format is defined by the official [PR Tracker protocol spec](https://docs.google.com/spreadsheets/d/1ArciEg1rkG_MHzSYWphje1s071a6kD2ojuD58nVmwAE/edit). A decompressed demo is a sequence of protocol messages, each one length-prefixed unit of the file:

| Size in bytes | Content |
|---|---|
| 2 | length `n` of the rest of the protocol message, unsigned 16-bit little-endian |
| 1 | type byte, selects the message type |
| `n - 1` | message body |

Damaged data yields every whole message before the damage, then raises `prd.DemoError`: at a protocol message of length 0, at data that ends partway through a protocol message, or at a body its parser can't read exactly, with bytes missing or left over. That last check is the only one that notices a desync, where stray bytes put every later boundary in the wrong place.

Inside a body, numbers are little-endian integers or 32-bit floats, strings are null-terminated and decoded as latin-1, and a position is three signed 16-bit integers `x, y, z`.

## Type bytes

The type byte of each message type, and its entry class, are in the message types table in `README.md`.

Any other type byte yields `UnknownMessage(type_byte, payload)`, so demos with message types this version doesn't know still parse.

## Single-entry messages

`VehicleAdd`, `FobAdd`, `FobRemove`, `RallyAdd`, `SquadName`, `ProjectileAdd` and `ProjectileRemove` hold one entry each, with its fields directly on the message. The game server's demo writer puts exactly one entry in each of these protocol messages, although the spec allows several for the first three.

Entries carry no count or separator, so if bytes remain in the body after one entry, the parser reads the next entry and yields it as a separate message of the same type. A protocol message with three entries yields three messages. This is a best-effort fallback with no guarantee: no known demo file contains such a protocol message, and the parser assumes the extra bytes are well-formed entries, which nothing confirms. Bytes that don't form a whole entry raise `prd.DemoError`. Don't rely on it. It is the one case where a protocol message yields more than one message, so yielded message counts can exceed protocol message counts.

Fields of each message type are in `src/prdemos/_messages.py`. Where the protocol spec disagrees with what the game server's demo writer actually writes (prdemos follows the writer) is in `protocol-discrepancies.md`.
