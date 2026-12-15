# Decision: split the clan tag from the player name

## Question

A player's name in a demo is the in-game name with the clan tag: `TAG nick`, or ` nick` (leading space) without a tag. The tag is chosen in game and can change between connects, so a player who disconnects and comes back under another tag shows up under another name. `GameState` and the ticket ledger key players by the full name, so that player becomes two people. What should the key be, and where do tag and nick live?

## Evidence

- `scripts/spikes/player_names.py` on PRTA Falcon 2020, Alliance Yamalia 2026, U777 Burning Sands 2024: every name has exactly one space, either leading (no tag: 73, 15, 38 names) or between tag and nick (57, 90, 65). No name has two spaces, so splitting at the first space is unambiguous on these demos.
- No tag change seen on these three demos (no nick under two full names, no hash under two names). It can happen: a player can reconnect with another tag.
- PR accounts refuse a duplicate name; the account name is the nick, without the tag.
- The game and PRSpy start a tagless name with a space. Some trackers may write tagless names without it (to check on older demos).

## Options

- Key by nick: `PlayerState.name` stays the full name as written, plus `tag: str` ("" without one) and `nick: str`; `GameState` keys by nick, so a tag change is the same `Player` with a new state.
- `PlayerState.name` becomes the nick and `tag` a separate field; the full name is rebuilt when needed. Shorter, but `name` then differs from what the demo wrote.
- Keep keying by full name and accept the split on a tag change.

## Decided (2026-12-14)

Key by nick. `PlayerState.name` stays as written; `tag` and `nick` are properties derived from it (split at the last space, so a name with no space is all nick). `Player.nick` is the key in `GameState` and the ledger; a second connected player with the same nick raises. Tests cover a tag change on reconnect and the duplicate. Renamed later the same day: `tag` is now `prefix`, the word the Stratagem Discord apps already use. Ledger counts unchanged on the three demos. Checked on 20 more demos: 2579 names, all with exactly one space.

## Leaning (before the decision)

Key by nick, with `tag` and `nick` as fields and the full name kept as written. The split happens once, where `PlayerAdd` is applied, and accepts names with no space at all (nick = the whole name).

## Blocks

Nothing now. A tag change mid-round splits one person into two in the ledger until this is done.
