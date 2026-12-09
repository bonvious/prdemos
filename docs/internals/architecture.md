# Architecture

## Overview

```
┌─────────────────────────────────────────────────────────────┐
│  _reader.py      read(path) → Iterator[Message]             │
│                  File I/O + zlib decompression              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  _parser.py      parse(bytes) → Iterator[Message]           │
│                  Binary parsing, Buffer class               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  _messages.py    Kill, Revive, PlayersUpdate, ...           │
│                  Typed dataclasses (public API)             │
└─────────────────────────────────────────────────────────────┘
```

`_vehicles.py` stands apart: a lookup helper that doesn't take part in parsing.

## Public API

The `prdemos` namespace is the only public API: `__init__.py` re-exports the public names and lists them in `__all__`. Every module has a leading underscore and is internal, so the file layout can change without breaking consumers. Consumers write `import prdemos` and use `prdemos.read`, `prdemos.Kill` and so on. Tests import internals from `prdemos._parser` and public names from `prdemos`.

## Modules

### _messages.py
All message types as `@dataclass(slots=True)`, all re-exported as `prdemos.<Name>`. Consumers use them for type hints, `isinstance` checks and `match` statements.

- `Position`: NamedTuple for coordinates
- `TeamSquad`: NamedTuple for a team and squad decoded from one packed byte
- `Message`: union of all message types
- 30+ message dataclasses grouped by domain. A message that carries several records is a plural wrapper around a list, for example `PlayersAdd(players: list[PlayerAdd])`.

### _parser.py
Binary parsing. Only `parse()` is public, re-exported as `prdemos.parse`. Everything else may change.

- `Buffer`: wraps bytes with a read position. Reads little-endian numbers, null-terminated latin-1 strings and positions.
- `parse_messages(data)`: splits raw bytes into `(type_byte, payload)` frames
- `parse_*` functions: one per message type, ordered by type byte
- `MSG_PARSERS`: dispatch table from type byte to parser function
- `parse(data)`: main entry point. Yields typed messages, and `UnknownMessage` for type bytes without a parser.

### _reader.py
File layer.

- `read(path, limit=None)`: re-exported as `prdemos.read`. Reads the file, decompresses it with zlib and yields from `parse()`

### _vehicles.py
- `get_ticket_cost(vehicle_name)`: re-exported as `prdemos.get_ticket_cost`. Tickets a team loses with a vehicle, matched from patterns in its template name: attack helicopters 10, transport helicopters and APCs 5, trucks 2, boats, deployables and statics 0. Unmatched names return 0.

## Data Flow

```
.PRdemo file
    │
    ▼ zlib.decompress()
raw bytes
    │
    ▼ parse_messages(): split length-prefixed frames
(type_byte, payload_buffer) tuples
    │
    ▼ MSG_PARSERS[type_byte](payload_buffer)
typed Message objects (Kill, Revive, ...)
```

prdemos keeps no state between messages. It doesn't track players, tickets or time: callers build the state they need from the message stream.

## Design Principles

1. **Messages are pure data**: no methods, no behavior, just fields
2. **Modules are internal**: only the `prdemos` namespace is public, so modules can be split, renamed or refactored freely
3. **Types are stable API**: message field names and types are the contract
4. **Minimal dependencies**: standard library only (struct, zlib, dataclasses)
