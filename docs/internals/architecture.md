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
│  _messages.py    Kill, Revive, PlayerUpdate, ...            │
│                  Typed dataclasses (public API)             │
└─────────────────────────────────────────────────────────────┘
```

`_vehicles.py` stands apart: the game's vehicle tables, which take no part in parsing. `_game_state.py` and `tickets.py` sit on top of the message stream: they read messages and never touch bytes.

## Public API

The `prdemos` namespace is the only public API: `__init__.py` re-exports the public names and lists them in `__all__`. Every module except `tickets` has a leading underscore and is internal, so the file layout can change without breaking consumers. Consumers write `import prdemos as prd` and use `prd.read`, `prd.Kill` and so on. Tests import internals from `prdemos._parser` and public names from `prdemos`.

## Modules

### _messages.py
All message types as `@dataclass(slots=True)`, all re-exported as `prdemos.<Name>`. Consumers use them for type hints, `isinstance` checks and `match` statements.

- `Position`: NamedTuple for coordinates
- `TeamSquad`: NamedTuple for a team and squad. The parser decodes it from one packed byte.
- `Message`: union of all message types
- 30+ message dataclasses named after the protocol's message types, ordered by type byte. A message whose body is a list of entries holds `<Message>Record` objects, for example `PlayerAdd(players: list[PlayerAddRecord])`. Sub-parts that aren't list entries keep their own names (`DodPoint`, `MapInfo`, `PlayerVehicle`).
- Seven single-entry messages (`VehicleAdd`, `FobAdd`, `FobRemove`, `RallyAdd`, `SquadName`, `ProjectileAdd`, `ProjectileRemove`) carry their entry's fields directly, following the demo writer.
- `Tickets`: base of `TicketsTeam1` (0x52) and `TicketsTeam2` (0x53), with `team` as a class constant, so one pattern matches both teams. For matching only, never yielded.

### _parser.py
Binary parsing. Only `parse()` is public, re-exported as `prd.parse`. Everything else may change.

- `Buffer`: wraps bytes with a read position. Reads little-endian numbers, null-terminated latin-1 strings and positions, and decodes the two packed squad bytes. `read_team_squad()` reads the team and squad byte (128 and up is team 2, the low 7 bits are the squad) into a `TeamSquad`. `read_squad_and_leader()` reads PLAYER_UPDATE's squad byte, where the high bit flags the squad leader instead, into `(squad, is_squad_leader)`.
- `parse_messages(data)`: splits raw bytes into protocol messages, as `(type_byte, payload)` tuples
- `parse_*` functions: one per message type, ordered by type byte
- `MSG_PARSERS`: dispatch table from type byte to a parser that turns the whole body into one message
- `SINGLE_ENTRY_PARSERS`: dispatch table for the seven single-entry types, to a parser that reads one entry and returns one message
- `split_entries(parse_entry, buf)`: calls an entry parser until the body is used up, yielding one message per entry. A best-effort fallback for protocol messages with more than one entry, which no known demo contains.
- `parse(data)`: main entry point. Looks the type byte up in `MSG_PARSERS`, then `SINGLE_ENTRY_PARSERS` (through `split_entries`). Yields typed messages, and `UnknownMessage` for type bytes without a parser.

### _reader.py
File layer.

- `read(path, limit=None)`: re-exported as `prd.read`. Reads the file, decompresses it with zlib and yields from `parse()`

### _vehicles.py
- `vehicle_type(template)`, `ticket_cost(template)` and `VehicleType`: re-exported as `prd.*`. The game's own type map and ticket costs, ported from `vehicleTypeMap` (`realityconstants.py`) and `C['TICKETS']` (`realityconfig_public.py`). The type is the first substring of the root template name found in the game's order, `UNKNOWN` when none matches. The cost is signed like `Entry.delta` (-10 for a tank) and 0 for types the game charges nothing for (unknown, static, asset, UAV, free boats). Custom server costs are not supported.

### _game_state.py
- `GameState(messages)`: re-exported as `prd.GameState`. An iterator: each step yields a frame's messages (those between two `Ticks`) as a tuple, after updating `frame` and `time`. Forward only, no seeking. It will hold live player, vehicle and flag objects updated in place as consumers need them.
- `Player` and `PlayerSnapshot`: re-exported as `prd.*`. `Player` is live: `GameState` writes its fields in place, and a reconnect brings back the same object. `PlayerSnapshot` is a frozen copy with the same fields from `player.snapshot()`, cached until a field changes: `Player.__setattr__` drops the cache on a real change. A test checks the two field lists match. Status is worked out from the alive flag and health together, so `_update` sets it before health.
- `Flag`: re-exported as `prd.*`. Live, created by `FlagList` and updated by `FlagUpdate`, with `owner` and `last_owner` (the team that held it before it last went neutral), which is all the game's capture rule needs.
- `Vehicle` and `VehicleSnapshot`: re-exported as `prd.*`. `Vehicle` is live, created by `VehicleAdd`, updated by `VehicleUpdate` (team, health), and kept in `state.round_vehicles` after `VehicleDestroyed`, so a later lookup by id still finds it. Seating is two-sided: `_move` sets `player.vehicle` and the vehicle's occupant list together, and `last_driver` on seat 0. `_destroy` takes the vehicle's snapshot at the `VehicleDestroyed` message, before the frame's `PlayerUpdate` unseats the occupants, and marks it `vanished` when the message comes after that update: the tracker's own update wrote it for a vehicle gone from the engine. A seat in a vehicle never added raises.

### tickets.py
Public submodule, reached as `prdemos.tickets`, because the ledger has its own family of types. `ledger(demo)` returns a `Ledger`: frozen `Entry`s, each a ticket change with its `cause` (`Down`, `Death`, `VehicleLoss`, `FlagLoss`, `Bleed`, `Unexplained`), and `uncharged`, losses no ticket charged. Composition, not inheritance: an entry has a cause, and the same cause object is what `uncharged` lists, with its own frame. `_TicketTracer` walks `GameState` once, frame by frame: `_read` decides everything that pairs by message order (a ticket right after a `Kill` or a costed `VehicleDestroyed` of its team, or right before a charged capture's `FlagUpdate`; an event loss without its ticket goes uncharged), status changes queue `_Pending` losses, and `_charge` pairs the frame's tickets with them.

## Data Flow

```
.PRdemo file
    │
    ▼ zlib.decompress()
raw bytes
    │
    ▼ parse_messages(): split length-prefixed protocol messages
(type_byte, payload_buffer) tuples
    │
    ▼ MSG_PARSERS[type_byte](payload_buffer), or
    ▼ split_entries(SINGLE_ENTRY_PARSERS[type_byte], payload_buffer)
typed Message objects (Kill, Revive, ...)
```

The parser keeps no state between messages. State lives above it in `GameState`, which applies the stream one frame at a time; the ticket ledger reads from it.

## Design Principles

1. **Messages carry no format knowledge**: decoding lives in the parser.
2. **Modules are internal**: only the `prdemos` namespace is public, so modules can be split, renamed or refactored freely
3. **Types are stable API**: message field names and types are the contract
4. **Minimal dependencies**: standard library only (struct, zlib, dataclasses)
5. **The tracker's code is the spec**: in practice `realitytracker.py` is the only demo writer, and the published protocol spec is incomplete and vague, so the library relies on that code's implementation details: what it writes, when, and in which order.
