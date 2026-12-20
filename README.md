# prdemos

Typed parser for Project Reality demo files (`.PRdemo`).

> **WARNING:** prdemos is 0.x, and the whole API is subject to change. Any release may rename, reshape or remove any public name, message type, field or module, without deprecation and without notice. Pin the exact version or commit you build on, and expect to update your code when you move.

Project Reality servers record each round to a `.PRdemo` tracker file: a zlib-compressed stream of game events. prdemos reads that stream and yields one typed dataclass per message. It has no runtime dependencies.

Documentation: https://bonvious.github.io/prdemos/

PyPI: https://pypi.org/project/prdemos/

## Requirements

Python 3.14 or newer.

## Install

With uv, inside your project:

```bash
uv add prdemos
```

With pip:

```bash
pip install prdemos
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

`prd.read(path)` opens a demo file and yields its messages; `prd.parse(data)` does the same for bytes already decompressed. Message types: [Messages](https://bonvious.github.io/prdemos/api/messages/). Reading: [Reader](https://bonvious.github.io/prdemos/api/reader/), [Parser](https://bonvious.github.io/prdemos/api/parser/).

### Game state (in development)

`prd.GameState.read(path)` walks a demo one frame at a time and keeps the players, vehicles, FOBs, rallies and flags as of the current frame. Details: [the game state guide](https://bonvious.github.io/prdemos/api/game-state/).

```python
import prdemos as prd

state = prd.GameState.read("tracker.PRdemo")
for _ in state:  # step frame by frame
    if state.time >= 600:  # ten minutes in
        break
print(len(state.players), "players,", len(state.fobs), "FOBs")
```

### Tickets module (in development)

`prdemos.tickets.ledger(demo)` explains every ticket change of a round as a typed entry: who went down, who died, which vehicles and flags were lost, when a team bled, what is still unexplained. Details: [the tickets guide](https://bonvious.github.io/prdemos/api/tickets/).

```python
from prdemos import tickets

for entry in tickets.ledger("tracker.PRdemo").entries:
    print(entry.time, entry.team, entry.delta, type(entry.cause).__name__)
```

## Development

Contributor notes, internals and the issue log: [dev/README.md](https://github.com/bonvious/prdemos/blob/master/dev/README.md).

## License

MIT, see [LICENSE](https://github.com/bonvious/prdemos/blob/master/LICENSE).
