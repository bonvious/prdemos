# prdemos

Fast parser for Project Reality demo files (`.PRdemo`).

Project Reality servers record each round to a `.PRdemo` tracker file: a zlib-compressed stream of game events. prdemos reads that stream and yields one typed dataclass per message. It has no runtime dependencies.

## Requirements

Python 3.14 or newer.

## Install

With uv, inside your project:

```bash
uv add git+https://github.com/bonvious/prdemos
```

With pip (needs git installed):

```bash
pip install git+https://github.com/bonvious/prdemos
```

## Usage

```python
import prdemos

names = {}
for msg in prdemos.read("tracker.PRdemo"):
    match msg:
        case prdemos.PlayerAdd(players=players):
            for p in players:
                names[p.id] = p.ign
        case prdemos.Kill(attacker=a, victim=v, weapon=w):
            print(f"{names.get(a, a)} killed {names.get(v, v)} with {w}")
```

Everything public is in the `prdemos` namespace: functions and all message types. Import it once and use `prdemos.Kill`, `prdemos.Ticks` and so on. The modules inside the package are private and can change. Dotted names in `case` also prevent a silent bug: `case Kill:` without parentheses captures every message into a variable named `Kill`, while `case prdemos.Kill:` can't capture.

- `prdemos.read(path, limit=None)` opens a demo file, decompresses it and yields messages. `limit` stops after that many messages.
- `prdemos.parse(data)` does the same for bytes you have already decompressed.

Game time comes from `Ticks` messages: each one advances the clock by its `ticks` value in 0.04 s units, and every message read before the next `Ticks` belongs to the same frame.

## Game state (in development)

`prdemos.GameState(messages)` walks a demo one frame (the messages between two `Ticks`) at a time:

```python
state = prdemos.GameState(prdemos.read("tracker.PRdemo"))
for messages in state.advance():
    print(state.frame, state.time, len(messages))
```

## Ticket ledger

`prdemos.tickets.ledger(demo)` returns one entry per ticket change, with `frame`, `time`, `team`, `delta` and `remaining`:

```python
from prdemos import tickets

for entry in tickets.ledger("tracker.PRdemo").entries:
    print(entry.time, entry.team, entry.delta, entry.remaining)
```

## Message types

All messages are dataclasses in the `prdemos` namespace, named after the protocol's message types, in type byte order:

| Type | Message | Entry |
|---|---|---|
| `0x00` | `ServerDetails` | - |
| `0x01` | `DodList` | `DodListRecord` |
| `0x10` | `PlayerUpdate` | `PlayerUpdateRecord` |
| `0x11` | `PlayerAdd` | `PlayerAddRecord` |
| `0x12` | `PlayerRemove` | - |
| `0x20` | `VehicleUpdate` | `VehicleUpdateRecord` |
| `0x21` | `VehicleAdd` | - |
| `0x22` | `VehicleDestroyed` | - |
| `0x30` | `FobAdd` | - |
| `0x31` | `FobRemove` | - |
| `0x40` | `FlagUpdate` | - |
| `0x41` | `FlagList` | `FlagListRecord` |
| `0x50` | `Kill` | - |
| `0x51` | `Chat` | - |
| `0x52` | `TicketsTeam1` | - |
| `0x53` | `TicketsTeam2` | - |
| `0x60` | `RallyAdd` | - |
| `0x61` | `RallyRemove` | - |
| `0x70` | `CacheAdd` | `CacheAddRecord` |
| `0x71` | `CacheRemove` | - |
| `0x72` | `CacheReveal` | `CacheRevealRecord` |
| `0x73` | `IntelChange` | - |
| `0x90` | `ProjectileUpdate` | `ProjectileUpdateRecord` |
| `0x91` | `ProjectileAdd` | - |
| `0x92` | `ProjectileRemove` | - |
| `0xA0` | `Revive` | - |
| `0xA1` | `KitAllocated` | - |
| `0xA2` | `SquadName` | - |
| `0xA3` | `SLOrders` | `SLOrdersRecord` |
| `0xF0` | `RoundEnd` | - |
| `0xF1` | `Ticks` | - |

A message whose body is a list of entries holds them in a list of `<Message>Record` objects, for example `PlayerUpdate(players=[PlayerUpdateRecord(...), ...])`. `VehicleAdd`, `FobAdd`, `FobRemove`, `RallyAdd`, `SquadName`, `ProjectileAdd` and `ProjectileRemove` always hold one entry in demo files, so their fields sit directly on the message: `RallyAdd(team_squad=..., position=...)`.

`TicketsTeam1` and `TicketsTeam2` share the base `Tickets`, which has a `team` class constant. `case prdemos.Tickets(team=t, tickets=n):` matches both. `Tickets` is for matching only: the parser never yields it.

A message type the parser doesn't know comes through as `UnknownMessage` with its raw payload, so newer demo files still parse.

Fields of every type, with notes on units and meaning: [src/prdemos/_messages.py](src/prdemos/_messages.py).

## Development

```bash
uv sync
just test
```

`just test-v` runs the tests verbosely. Extra arguments go straight to pytest, for example `just test -k kill`.

Scripts:

- `uv run python scripts/bench_read.py DEMO` times `prdemos.read()` over a full demo file.
- `uv run python scripts/extract_fixture.py DEMO` cuts the first 50 messages of a demo into `tests/fixtures/small.PRdemo`, replacing the current test fixture.

[docs/protocol-discrepancies.md](docs/protocol-discrepancies.md) lists where the tracker protocol spec and the realitytracker parser disagree, and which side prdemos follows.

## License

MIT, see [LICENSE](LICENSE).
