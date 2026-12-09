# RFC-001: Game State Tracking & Iteration

## Context

prdemos needs an object that reads a PRdemo file, tracks game state (players, squads, vehicles, etc.), and lets users iterate through the game. Key design decisions:

1. What does iteration look like?
2. What is the iteration unit?
3. What does `next()` return?
4. When is state consistent?

## Message vs Tick iteration

### Messages (finest granularity)
```python
for msg in game:
    # 63,000 iterations per demo
    # game state updates after each message
```
- Pro: access to every event
- Con: mid-tick state may be inconsistent (e.g. vehicle destroyed but passengers not yet updated)
- Con: very noisy (TICKS alone = 16k messages)

### Ticks (time-grouped)
```python
for tick in game:
    # 16,000 iterations per demo (~0.3s each)
    # all messages in tick processed atomically
    # tick.messages available if needed
```
- Pro: state is consistent after each tick
- Pro: natural time boundary (realitytracker uses this pattern)
- Pro: fewer iterations
- Pro: can still access individual messages via tick.messages
- Con: slightly coarser granularity

### Recommendation: Tick-based iteration

realitytracker processes all messages until TICK, then breaks. This is the atomic unit of game time. Each tick guarantees consistent state.

Users who need message-level access can inspect `tick.messages`.

## What does next() return?

Options considered:

| Returns | Pro | Con |
|---------|-----|-----|
| Message | Know what changed | State on object, easy |
| State snapshot | Self-contained | Copy is expensive, reference mutates |
| Tick object | Messages + metadata (time, tick number) | Slightly more complex |
| Nothing | Simple | No info about what happened |

### Recommendation: Tick object

A tick contains:
- `tick.messages` - list of messages processed in this tick
- `tick.time` - game time at this tick
- `tick.number` - tick counter

State lives on the game object (game.players, game.server, etc.).

## Object naming

"GameState" sounds like a static snapshot. The object mutates over time.

Options: Game, Demo, Round, Replay, Tracker

**Game** or **Demo** feel most natural:
```python
game = prdemos.load(path)
for tick in game:
    print(game.players)
```

## Initial state

The demo starts with a burst of setup messages before the first TICK:
- SERVER_DETAILS
- PLAYER_ADD (initial players)
- FLAG_LIST
- DOD_LIST
- VEHICLE_ADD

`load()` processes these setup messages. After load, game.server, game.players, game.flags are populated. Iteration starts from the first TICK.

## Data representation

Currently using TypedDicts for entities (Player, Vehicle, etc.):
- Zero runtime overhead (just dicts with type hints)
- IDE autocomplete works
- Easy to switch to dataclasses/slots later for performance
- Plan to benchmark dict vs dataclass vs dataclass+slots later

### Message typing

Two layers:
- `Message` (dataclass): universal container from `read()`, has `type: str` and `data: dict`
- `KillData`, `ReviveData`, etc. (TypedDicts): type the `data` dict for specific message types

Options considered:
| Option | Pro | Con |
|--------|-----|-----|
| KillMessage as dataclass subclass of Message | isinstance dispatch, auto type field | Runtime overhead (63k msgs/demo), inconsistent with TypedDict entities |
| KillMessage as TypedDict replacing Message | Zero overhead, flat access | No relation to Message base, needs type field (redundant) |
| KillMessage as TypedDict wrapping KillData | Types whole message with nesting | Extra wrapper buys nothing - type string already tells you the shape |
| **KillData as TypedDict for msg.data** | Zero overhead, no redundant type field, consistent with entity pattern | No runtime connection between type string and data shape |

Decision: TypedDict for `data` only (KillData pattern). The `type` field already identifies the message - a separate KillMessage wrapper adds nothing. Naming: `XxxData` not `XxxMessage`, because it types the data payload, not the whole message.

```python
if msg.type == "KILL":
    data: KillData = msg.data
    data["attacker"]  # IDE autocomplete works
```

## Architecture

```
prdemos.load(path) → Game object
                      ├── .server (ServerInfo)
                      ├── .players (dict[int, Player])
                      ├── .vehicles (dict[int, Vehicle])
                      ├── .flags (dict[int, Flag])
                      ├── .tickets (tuple[int, int])
                      └── __iter__ → yields Tick objects
                                      ├── .messages
                                      ├── .time
                                      └── .number
```

Low-level access still available:
```python
# For custom processing without state tracking
for msg in prdemos.read(path):
    ...
```

## Open questions

- Should Tick also expose filtered accessors? (tick.kills, tick.chats)
- Should game object support seeking (go to tick N)?
  - realitytracker checkpoints every 100 ticks for this
  - Not needed for batch analysis, useful for interactive tools
- How to handle ROUNDEND? Stop iteration? Yield special tick?
- Performance: for batch processing many files, how much overhead does state tracking add vs raw message iteration?
