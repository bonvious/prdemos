# Demo format

The byte layout of a `.PRdemo` file, for working on the parser. The message types are in the `prdemos` package docstring.

A `.PRdemo` file is a zlib-compressed stream, defined by the official [PR Tracker protocol spec](https://docs.google.com/spreadsheets/d/1ArciEg1rkG_MHzSYWphje1s071a6kD2ojuD58nVmwAE/edit). Decompressed, it is a sequence of protocol messages, each one length-prefixed unit:

| Size in bytes | Content |
|---|---|
| 2 | length `n` of the rest of the protocol message, unsigned 16-bit little-endian |
| 1 | type byte, selects the message type |
| `n - 1` | message body |

Inside a body, numbers are little-endian integers or 32-bit floats, strings are null-terminated and decoded as latin-1, and a position is three signed 16-bit integers `x, y, z`.

Where the protocol spec disagrees with what the demo writer actually writes, prdemos follows the writer: `protocol-discrepancies.md`.
