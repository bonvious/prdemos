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
        case prdemos.PlayersAdd(players=players):
            for p in players:
                names[p.id] = p.ign
        case prdemos.Kill(attacker=a, victim=v, weapon=w):
            print(f"{names.get(a, a)} killed {names.get(v, v)} with {w}")
```

Everything public is in the `prdemos` namespace: functions and all message types. Import it once and use `prdemos.Kill`, `prdemos.Ticks` and so on. The modules inside the package are private and can change. Dotted names in `case` also prevent a silent bug: `case Kill:` without parentheses captures every message into a variable named `Kill`, while `case prdemos.Kill:` can't capture.

- `prdemos.read(path, limit=None)` opens a demo file, decompresses it and yields messages. `limit` stops after that many messages.
- `prdemos.parse(data)` does the same for bytes you have already decompressed.

Game time comes from `Ticks` messages: each one advances the clock by its `ticks` value, and every message read before the next `Ticks` belongs to the current tick.

## Message types

All messages are dataclasses in the `prdemos` namespace:

- **Meta**: `ServerDetails`, `Ticks`, `RoundEnd`
- **Players**: `PlayersAdd`, `PlayersUpdate`, `PlayerRemove`, `KitAllocated`
- **Combat**: `Kill`, `Revive`, `Chat`
- **Vehicles**: `VehiclesAdd`, `VehiclesUpdate`, `VehicleDestroyed`
- **Projectiles**: `ProjsAdd`, `ProjsUpdate`, `ProjsRemove`
- **Teams**: `FobsAdd`, `FobsRemove`, `RalliesAdd`, `RallyRemove`, `SquadNames`, `SLOrders`, `Tickets`
- **Objectives**: `FlagList`, `FlagUpdate`, `CachesAdd`, `CacheRemove`, `CachesReveal`, `IntelChange`, `DodList`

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
