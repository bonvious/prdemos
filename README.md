# prdemos

Fast parser for Project Reality demo files (`.PRdemo`).

> [!WARNING]
> **prdemos is 0.x: the whole API is subject to change.** Any release may rename, reshape or remove any public name, message type, field or module, without deprecation and without notice. Pin the exact version or commit you build on, and expect to update your code when you move.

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

Everything public is in the `prdemos` namespace. 

### Reading raw messages
```python
import prdemos as prd

names = {}
for msg in prd.read("tracker.PRdemo"):
    match msg:
        case prd.PlayerAdd(players=players):
            for p in players:
                names[p.id] = p.ign
        case prd.Kill(attacker=a, victim=v, weapon=w):
            print(f"{names.get(a, a)} killed {names.get(v, v)} with {w}")
```

`prd.read(path)` opens a demo file and yields its messages; `prd.parse(data)` does the same for bytes already decompressed. Message types: [docs/api/messages.md](docs/api/messages.md). Reading: [docs/api/reader.md](docs/api/reader.md), [docs/api/parser.md](docs/api/parser.md).

### Game state (in development)

`prd.GameState.read(path)` walks a demo one frame at a time and keeps the players, vehicles, FOBs, rallies and flags as of the current frame. Details: [docs/api/game-state.md](docs/api/game-state.md).

```python
state = prd.GameState.read("tracker.PRdemo")
for _ in state:  # step frame by frame
    if state.time >= 600:  # ten minutes in
        break
print(len(state.players), "players,", len(state.fobs), "FOBs")
```

### Tickets module (in development)

`prdemos.tickets.ledger(demo)` explains every ticket change of a round as a typed entry: who went down, who died, which vehicles and flags were lost, when a team bled, what is still unexplained. Details: [docs/api/tickets.md](docs/api/tickets.md).

```python
from prdemos import tickets

for entry in tickets.ledger("tracker.PRdemo").entries:
    print(entry.time, entry.team, entry.delta, type(entry.cause).__name__)
```

## Development

```bash
uv sync
just test
```

`just test-v` runs the tests verbosely. Extra arguments go straight to pytest, for example `just test -k kill`.

Scripts:

- `uv run python scripts/bench_read.py DEMO` times `prd.read()` over a full demo file.
- `uv run python scripts/extract_fixture.py DEMO` cuts the first 50 messages of a demo into `tests/fixtures/small.PRdemo`, replacing the current test fixture.

`scripts/spikes/` holds one-off measurements behind the facts and decisions in `docs/` and `issues/`. A spike records the code as it was when it ran and may stop working once that code changes, so `just check` lints spikes but does not type-check them.

[docs/protocol-discrepancies.md](docs/protocol-discrepancies.md) lists where the tracker protocol spec and the realitytracker parser disagree, and which side prdemos follows.

## License

MIT, see [LICENSE](LICENSE).
