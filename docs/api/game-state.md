# game state (in development)

## GameState

```python
state = prd.GameState(prd.read("tracker.PRdemo"))
for messages in state.advance():
    print(state.frame, state.time, len(messages))
```

`prd.GameState(messages)` walks a demo one frame at a time. A frame is the messages between two `Ticks`. Each step of `advance()` yields that frame's messages as a tuple, with the state already updated by them: `state.frame` counts the `Ticks` seen and `state.time` is seconds since the first message. Forward only, no seeking.

## Players

- `state.players` holds the players connected now, `state.everyone` everyone who connected this round, departed players included. Departed players are those in `everyone` but not in `players`.
- A `Player` is the person and `player.state` what is true of them now: a frozen `PlayerState`, replaced on every change. A state kept from an earlier frame stays true to that frame.
- A reconnect brings back the same `Player`, so `is` compares people. Players are keyed by nick, the name without the clan prefix: unique among connected players, and kept when a player comes back under another prefix. `player.nick` is short for `player.state.nick`; `state.prefix` is the prefix, "" without one, and `state.name` the name as written.
- `player.state.id` is the current slot, or the last one after leaving. Slots are reused by other players, so the id is not an identity. `state.player(id)` resolves a slot in the current frame's messages to whoever holds it now.
- `state.status` says where the soldier is: `prd.Status.UP`, `DOWN` (can be revived), `DEAD` (spawn screen, after a death or before the first spawn) or `DISCONNECTED`. Trust it over `health`: the tracker writes health truncated, so a soldier up below 1 HP reads 0, and -2 for a man down.
- A field the tracker never wrote holds the tracker's own default: 0 for team, squad, health and the score counters, `DEAD` for status.
- A departed player has no soldier, no vehicle and no squad, which the game does to a leaving player and the tracker doesn't write. Team and score counters stay as last written.
