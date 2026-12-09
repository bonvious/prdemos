# parser

## parse

```python
prdemos.parse(data)
```

Parses an already decompressed demo and yields its messages in order, one typed object per message. `prdemos.read()` is this plus reading the file and `zlib.decompress()`.

```python
import zlib
import prdemos

data = zlib.decompress(open("tracker.PRdemo", "rb").read())
for msg in prdemos.parse(data):
    print(msg)
```

## Wire format

The format is defined by the official [PR Tracker protocol spec](https://docs.google.com/spreadsheets/d/1ArciEg1rkG_MHzSYWphje1s071a6kD2ojuD58nVmwAE/edit). A decompressed demo is a sequence of frames:

| Size in bytes | Content |
|---|---|
| 2 | frame length `n`, unsigned 16-bit little-endian |
| 1 | type byte, selects the message type |
| `n - 1` | message body |

Parsing stops without an error at a frame of length 0, or at a frame that runs past the end of the data. Data cut off mid-frame yields every complete message before the cut.

Inside a body, numbers are little-endian integers or 32-bit floats, strings are null-terminated and decoded as latin-1, and a position is three signed 16-bit integers `x, y, z`.

## Type bytes

| Type byte | Message |
|---|---|
| `0x00` | `ServerDetails` |
| `0x01` | `DodList` |
| `0x10` | `PlayersUpdate` |
| `0x11` | `PlayersAdd` |
| `0x12` | `PlayerRemove` |
| `0x20` | `VehiclesUpdate` |
| `0x21` | `VehiclesAdd` |
| `0x22` | `VehicleDestroyed` |
| `0x30` | `FobsAdd` |
| `0x31` | `FobsRemove` |
| `0x40` | `FlagUpdate` |
| `0x41` | `FlagList` |
| `0x50` | `Kill` |
| `0x51` | `Chat` |
| `0x52` | `Tickets` for team 1 |
| `0x53` | `Tickets` for team 2 |
| `0x60` | `RalliesAdd` |
| `0x61` | `RallyRemove` |
| `0x70` | `CachesAdd` |
| `0x71` | `CacheRemove` |
| `0x72` | `CachesReveal` |
| `0x73` | `IntelChange` |
| `0x90` | `ProjsUpdate` |
| `0x91` | `ProjsAdd` |
| `0x92` | `ProjsRemove` |
| `0xA0` | `Revive` |
| `0xA1` | `KitAllocated` |
| `0xA2` | `SquadNames` |
| `0xA3` | `SLOrders` |
| `0xF0` | `RoundEnd` |
| `0xF1` | `Ticks` |

Any other type byte yields `UnknownMessage(type_byte, payload)`, so demos with message types this version doesn't know still parse.

Fields of each message type are in `src/prdemos/_messages.py`. Where the protocol spec disagrees with what the game server's demo writer actually writes (prdemos follows the writer) is in `protocol-discrepancies.md`.
