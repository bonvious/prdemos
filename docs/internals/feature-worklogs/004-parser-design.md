# ADR-001: Parser Design

## Context

Two existing PR demo parsers were evaluated:

1. **my-prdemoanalyzer** - procedural, manual position tracking via `(value, pos)` tuples, `read_instructions` list pattern
2. **demo_analyzer (cassius23)** - DRF-style declarative fields with metaclass, DataView buffer abstraction, FlagsField with validators

## Decision

When prdemos replaces demo_analyzer's internals, the parser will combine strengths of both:

**From my-prdemoanalyzer:**
- Simple string reading (`bytes.find(b"\x00")` instead of byte-by-byte loop)
- Straightforward control flow, no metaclass magic

**From demo_analyzer:**
- Buffer abstraction (auto-advancing position, bounds checking)
- Flag-based conditional field parsing (essential for PLAYER_UPDATE, VEHICLE_UPDATE)
- Composition for nested structures (e.g. Position inside PlayerUpdate)

**New in prdemos:**
- No DRF-style metaclass/serializer pattern (over-engineered for read-only parsing)
- No encode support (we only read demos, never write them)
- Performance-conscious (batch processing many files)

## Status

Using demo_analyzer as temporary dependency. Native parser to be implemented later.

# RFC-003: Native PRdemo Binary Parser

Replace demo_analyzer dependency with a fast native parser in prdemos.

## Motivation

demo_analyzer benchmark: 37s for 63k messages (~583 µs/msg). Critical bottlenecks:
- StringField reads one byte at a time in Python loop
- type_to_serializer creates a new dict on every call (63k allocations)
- Metaclass/serializer framework overhead

## Architecture

Two modules: `types.py` (public API) and `parser.py` (internal). No metaclass/serializer framework. Three layers:

### 1. Buffer class
Wraps `bytes` with position tracking and `__slots__`. Methods:
- `read(n)`, `read_uint8()`, `read_int8()`, `read_int16()`, `read_uint16()`, `read_int32()`, `read_float()`, `read_bool()` — struct.unpack_from at current position
- `read_string()` — `bytes.index(b"\x00")` scan (C-level), decode ascii, advance past null
- `read_position()` — 3x int16 → tuple
- `remaining()` — bytes left

### 2. Parser functions
One plain function per message type returning typed dataclasses: `parse_kill(buf) -> Kill`, etc.

Three patterns:
- **Simple**: fixed fields read sequentially (KILL, REVIVE, TICKS, PLAYER_REMOVE, etc.)
- **List**: repeat-until-buffer-empty with wrapper dataclass (PLAYER_ADD, VEHICLE_ADD, etc.) — e.g., `PlayersAdd(players=[PlayerAdd(...), ...])`
- **Flags-based**: read uint16/uint8 flags, conditionally read fields based on bits (PLAYER_UPDATE, VEHICLE_UPDATE)

Special cases:
- **PLAYER_UPDATE**: uint16 flags field, 15 possible conditional fields including nested vehicle (id + optional seat_name/seat_number if id >= 0) and position (3x int16)
- **SERVER_DETAILS**: many strings + nested map (name, gamemode, layer) + timestamp
- **DOD_LIST**: header fields + `num_points` × (float x, float z)

### 3. Message dispatch and file reading
- Module-level dict: `MSG_PARSERS = {0x50: ("KILL", parse_kill), 0xA0: ("REVIVE", parse_revive), ...}`
- `parse_messages(data: bytes)` — iterate length-prefixed messages, yield (type_byte, Buffer)
- `read(path)` — zlib.decompress, call parse_messages, dispatch to parser, yield Message(type, data)

## PLAYER_UPDATE flags (most complex message)

```
Flags uint16, then id uint8, then conditional fields:
0x0001 team        → int8
0x0002 squad       → uint8
0x0004 vehicle     → int16 id; if id >= 0: string seat_name, int8 seat_number
0x0008 health      → int8
0x0010 score       → int16
0x0020 teamwork    → int16
0x0040 kills       → int16
0x0100 deaths      → int16
0x0200 ping        → int16
0x0800 is_alive    → bool
0x1000 is_joining  → bool
0x2000 position    → 3x int16
0x4000 rotation    → int16
0x8000 kit_name    → string
```

Note: 0x0080 (teamkills) is in demo_analyzer's flags enum but the protocol spec lists deaths at 0x0100 and skips 0x0080. Need to verify against real data — demo_analyzer may have it wrong or the protocol doc may be incomplete.

## SERVER_DETAILS layout

```
int32   version
float   demo_time_per_tick
string  ip_port
string  server_name
uint8   max_players
uint16  round_length
uint16  briefing_time
string  map_name
string  map_gamemode
uint8   map_layer
string  blufor_team
string  opfor_team
int32   start_time (unix timestamp)
uint16  tickets1
uint16  tickets2
float   map_size
```

Note: demo_analyzer wraps map fields in a nested "map" dict. We should match that for compatibility with GameState.handle() which reads `msg.data.get("map", {}).get("name", "")`.

## Progress

- [x] Step 1: Buffer class — `__slots__`, struct.unpack_from, bytes.index for strings
- [x] Step 2: Message framing — parse_messages yields (type_byte, Buffer)
- [x] Step 3: Simple parsers — TICKS, ROUNDEND, KILL, REVIVE
- [x] Step 4: More simple parsers — PLAYER_REMOVE, TICKETS, FLAG_UPDATE, INTEL_CHANGE, CHAT, KIT_ALLOCATED, RALLY_ADD/REMOVE, SQUAD_NAME
- [x] Step 5: List parsers — PLAYER_ADD, VEHICLE_ADD, FOB_ADD/REMOVE, FLAG_LIST, CACHE_ADD/REMOVE/REVEAL, SL_ORDERS, DOD_LIST, VEHICLE_DESTROYED
- [x] Step 6: PLAYER_UPDATE (flags-based conditional fields)
- [x] Step 7: VEHICLE_UPDATE (flags-based)
- [x] Step 8: SERVER_DETAILS
- [x] Step 9: Dispatch table + `read()` function replacing demo_analyzer
- [x] Step 10: Wire into reader.py, run existing tests
- [x] Step 11: Benchmark vs 37s baseline — **16x faster: 2.3s vs 37s**
- [x] Step 12: Remove demo-analyzer dep from pyproject.toml

## Files

```
src/prdemos/
├── types.py        — all message dataclasses + Position (public API)
├── parser.py       — Buffer, parse functions, MSG_PARSERS dispatch (internal)
├── reader.py       — read(path) with zlib decompression
└── game_state.py   — GameState using typed dataclasses

tests/
├── test_parser.py  — 45 unit tests for parser functions
├── test_reader.py  — 4 integration tests
└── test_game_state.py — 8 tests for GameState
```

## Results

**Before (demo_analyzer):** 37s for 63k messages (583 µs/msg)
**After (native parser):** 2.6s for 63k messages (41 µs/msg) — **14x faster**

All 63102 messages now parsed including projectiles.

## Verification
- All 57 tests pass
- `scripts/bench_read.py` shows 14x speedup

## Future optimizations

### Low-hanging fruit (pure Python)
- Pre-compile struct formats with `struct.Struct()` — avoids format string parsing on every call
- Avoid slice copy in `parse_messages` — pass offset to Buffer instead of `Buffer(msg_bytes[1:])`
- Use `memoryview` instead of bytes slicing

### Medium effort
- Batch struct unpacking — read multiple fields at once with `struct.unpack_from("<hBhh", ...)`
- Message filtering — skip unwanted types without deserializing (just jump payload bytes)

### High effort (native code)
- PyO3/maturin Rust extension — could get to <100ms for the full file
- Cython for hot paths (Buffer class, parse_player_update)

## Design decisions

### Position representation
Using `NamedTuple` for Position:
```python
class Position(NamedTuple):
    x: int  # east/west
    y: int  # vertical (altitude)
    z: int  # north/south
```

**Alternatives considered:**
- `tuple[int, int, int]` — no named access, less readable
- `@dataclass` — more memory, no tuple unpacking
- NamedTuple chosen: named access (`pos.x`), tuple unpacking (`x, y, z = pos`), immutable, memory efficient

### List messages
Using wrapper dataclasses with vectors inside (matching Go/Rust pattern):
```python
@dataclass(slots=True)
class PlayerUpdates:
    updates: list[PlayerUpdate]
```

**Alternatives considered:**
- Yield individual items — loses "same tick" grouping
- Yield bare `list[PlayerUpdate]` — no type distinction, awkward in union types

### Message type alias vs abstract base class
Using a Union type alias for the `Message` type:
```python
Message = Kill | Revive | PlayersAdd | PlayersUpdate | ...

def parse(data: bytes) -> Iterator[Message]:
    ...
```

**Option 1: Union type alias (chosen)**
```python
@dataclass(slots=True)
class Kill:
    attacker: int
    victim: int
    weapon: str

Message = Kill | Revive | ...
```
Pros:
- Zero runtime overhead — just plain dataclasses, no inheritance chain
- Simpler — no class hierarchy
- Type checker enforces exhaustive matching in match/case

Cons:
- Can't do `isinstance(msg, Message)` at runtime (Union is not a class)
- Closed set — consumers can't add new message types

**Option 2: Abstract base class**
```python
class Message(ABC):
    pass

@dataclass(slots=True)
class Kill(Message):
    attacker: int
    victim: int
    weapon: str
```
Pros:
- Can do `isinstance(msg, Message)` to check if something is any message
- Can add shared methods/properties to all messages (e.g., `to_bytes()`)
- Extensible — consumers could subclass

Cons:
- Slight memory overhead (inheritance in MRO)
- More complex class hierarchy
- We don't need shared behavior

**Decision:** Union chosen because the message set is fixed by the binary protocol, messages have no shared behavior, and we want minimal overhead. The `Message` type alias is exported for consumers who want to type-annotate their code.

## Reference implementations (cassius23)

### go-prbf2/prdemo (Go)
- Reflection-based parsing with struct tags for conditional fields
- Streaming I/O with `io.SectionReader` — avoids full message buffering
- Lazy deserialization — only parse fields present based on flags
- Nil pointers for absent optional fields
- List messages yield wrapper structs with vectors inside (e.g., `PlayersUpdate{[]PlayerUpdate}`)

### lib-pr-demo (Rust)
- Procedural macros (`DecodeMultiple`, `DecodeWithFlags`) for repetitive decode loops
- Bincode with `SkipFixedArrayLength` — no length prefix overhead for vectors
- `Cursor` for zero-copy reads from buffer
- Message filtering — can skip unwanted types at reader level
- Only 5 of 33 message types fully implemented, but complete protocol spec
- Same flag gaps (0x0080, 0x0400 unused) — confirms our protocol understanding
