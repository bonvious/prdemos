# Architecture

## Overview

```
┌─────────────────────────────────────────────────────────────┐
│  game_state.py   GameState, GameTick, GameInfo              │
│                  Stateful tracking over time                │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  reader.py       read(path) → Iterator[Message]             │
│                  File I/O + zlib decompression              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  parser.py       parse(bytes) → Iterator[Message]           │
│                  Binary parsing, Buffer class               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│  messages.py     Kill, Revive, PlayerUpdate, ...            │
│                  Typed dataclasses (public API)             │
└─────────────────────────────────────────────────────────────┘
```

## Modules

### messages.py (Public API)
All message types as `@dataclass(slots=True)`. This is the stable public API — consumers import these types for type hints and isinstance checks.

- `Position` — NamedTuple for coordinates
- `Message` — Union type of all message types
- 30+ message dataclasses grouped by domain

### parser.py (Internal)
Binary parsing implementation. Not part of public API.

- `Buffer` — wraps bytes with position tracking, provides `read_uint8()`, `read_string()`, etc.
- `parse_*` functions — one per message type
- `MSG_PARSERS` — dispatch table mapping type bytes to parser functions
- `parse(data)` — main entry point, yields typed messages

### reader.py
Thin file I/O layer.

- `read(path, limit=None)` — opens file, decompresses with zlib, calls `parse()`

### game_state.py
Stateful message processing.

- `GameState` — tracks players, server info, kills over time
- `GameTick` — one tick's worth of messages
- Iterating over `GameState` yields ticks

## Data Flow

```
.PRdemo file
    │
    ▼ zlib.decompress()
raw bytes
    │
    ▼ parse_messages() — extract length-prefixed frames
(type_byte, payload_buffer) tuples
    │
    ▼ MSG_PARSERS[type_byte](payload_buffer)
typed Message objects (Kill, Revive, ...)
    │
    ▼ GameState.handle()
accumulated state (players dict, kills list, ...)
```

## Design Principles

1. **Messages are pure data** — no methods, no behavior, just fields
2. **Parser is internal** — can refactor freely without breaking consumers
3. **Types are stable API** — message field names/types are the contract
4. **Minimal dependencies** — stdlib only (struct, zlib, dataclasses)
