# Plan: flag table, active flags, area-sum bleed

Status (2026-12-16): steps 1-3 built and step 3 reworked to per-flag markers, on branch `flag-table` in its own worktree; checks and 146 tests pass; step 4 next. Picks up the backlog item "Flag table from map configs".

## Why

Time on and off the objective needs to know which flags each team can attack. The demo does not carry it: the game derives it from config values (`supplyGroupId`, `unableToChangeTeam`) and ownership. The same table gives bleed by the game's own rule and the real mains, which fix the bleed the last-flag rule misses (`docs/api/tickets.md`, Bleed).

## How the game picks active flags (AAS)

- `supplyGroupId` packs three numbers (`realitycore.py:195-219`): the group (order along the front), how many of the group's flags to keep, and the route. Five digits are padded to six; six digits are two per number, else one each. `-1` or below 1 is in no group.
- Before the round, `setupRoutes` (`gamemodes/cq.py:58`) keeps route 0 plus one random route (a route's group replaces route 0's group of the same number), keeps a random subset of each group, and `setupFlags` deletes the rest.
- `updateObjectives` (`gamemodes/cq.py:147`), on every capture and neutralize: groups sort ascending; team 1 walks them upward, team 2 downward, past each group it holds whole. The next group is its attack group. A flag is active for a team when it is in that group (or group 99, always capturable), the team may capture it, and the team does not hold it.
- `isCPCapturableByTeam` (`realityflags.py:83`): not `unableToChangeTeam`, and `allowCaptureByTeam`. No stock AAS config sets `allowCaptureByTeam`.

So the random picks are visible in the demo: deleted flags are invalid by round start and `Flags.sendAll` skips them (`realitytracker.py:925`). Active flags are a pure function of the table's group per flag and the demo's ownership.

## Checked (2026-12-16)

Demo flag lists against the current install's configs, as one route pick plus group picks:

- 40 recent pub AAS demos: all match. Donbas 64 looked off at first; it is a route's group replacing route 0's group 6, as the game does.
- 54 event demos: 14 are on maps the install lacks (event or removed maps). Of the other 40, 37 match. Two misses are Bijar Canyons 32, a map no longer in the game, so as good as custom; one is Kafar Halab 16 from 2024, which kept both flags of groups 3, 4 and 5 where today's config keeps one of each pair. One table from the current install will not fit old demos.
- Stock maps: the map gallery's level list (`https://mapgallery.realitymod.org/json/levels.json`, 83 levels) names folders exactly as the install does. The install has 19 more, custom, test or removed maps (Bijar Canyons, Burning Sands Old ZL, the RMP maps and others).
- Vung Ro 64: flags 4 and 9 start with another owner than the config's `team` on both event demos, not on the pub one. The event demos are from 2023, an older layout: flag 4 sits 102 m from today's config position.

- Step 2 (`_flag_table.py`, `mismatch`): the 54 bank demos and the 200 latest pub AAS demos. All 200 pub rounds are known. Of the bank, 28 are known, 22 are on layers not in the table (custom, event and removed maps) and 4 do not fit: Vung Ro 64 twice (2023, flag 4 moved 102 m), Hades Peak 64 (2024, flag 202 moved 11 m) and Kafar Halab 16 (2024, group 5 kept both flags). Known flags lie at most 1.6 m from their config position, as whole-metre demo positions allow; the tolerance is 2 m.
- Step 3 (`Flag.attackers`; the same counts before the rework, as `GameState.active_flags`): in the 228 known rounds, 1,568 of 1,615 captures and neutralizes were of a flag the acting team attacked at the time. The other 47 were of a flag that team attacked earlier, since its last change: a take under way finishes when its flag loses the marker, because `updateCapture` checks only a flag at rest (`realityflags.py:238`). None was of a flag never attacked.

## Steps

Each step ends with results shown before the next.

1. **Table.** Extend `scripts/extract_flag_table.py` with each flag's group, keep count, route and whether it is uncapturable (`unableToChangeTeam`). Keep only the stock maps, those in the gallery's level list; custom maps fall back. Generate `src/prdemos/_flag_table.json` from the current install and ship it as package data. Report layer count, size and layers left out.
2. **Layer match.** A private module looks a round's flags up by map, mode and layer. The layer is known when every demo flag is in the table at its position, every uncapturable flag is present, and the flags form one valid pick (route 0 plus at most one route, group counts as configured). Otherwise unknown. Verify across the bank and pub demos: count of known and unknown, and why each unknown is unknown.
3. **Active flags in `GameState`.** `Flag` gains its group and whether it is a main; `GameState` gives each team's active flags, or None on an unknown layer. Port `updateObjectives`. Unit tests on small made-up layers: order for each team, a group that needs all its flags held, group 99, mains. Demo check: every capture and neutralize in every known round was of a flag active for the acting team.
4. **Bleed by area sum.** On a known layer, a team bleeds when the enemy's summed `areaValue` is at least 100 and larger than its own (`updateTicketLoss`, `calcTicketLossForTeam`), and mains come from the table. Unknown layers keep the last-flag rule and the radius mains. Compare `Bleed` and `Unexplained` counts on the bank before and after.
5. **Docs.** `docs/tickets.md`, `docs/api/game-state.md`, `docs/api/tickets.md` (Bleed misses), `docs/internals/facts.md` (route picks visible in the demo; Vung Ro owners), the ledger's `design.md`, and the backlog item removed.

Time on and off the objective is analysis on top of step 3, outside the library. A flag a squad is still draining stays its objective after it stops being active (see step 3 results), so the analysis keeps a flag as objective until it next changes hands.

## Words

Players call a flag active when it has a marker: attack (red, or the revealed variant when its take would make the loser bleed) for the team that can take it, defend (blue, or revealed) for its owner when the enemy can take it. The game's markers follow `updateObjectives` (`gamemodes/cq.py:196-207`): for each flag in team A's attack group that A does not hold, A gets an attack marker, and the enemy a defend marker if it owns the flag. A neutral flag in A's attack group gives A an attack marker and the enemy none. Both teams can attack the same neutral flag. So "active" in the docs means any marker: `Flag.attackers` holds the attack markers and `Flag.defender` the defend marker.

## Step 3 rework (done 2026-12-16, the user's go)

- `GameState.active_flags(team)` is replaced by `Flag.attackers`: the teams with an attack marker on the flag, a set, so a neutral flag both teams can take has both. None on an unknown layer.
- Stored, not computed per call: set on `FlagList` and after each `FlagUpdate`, as the game recomputes only on capture and neutralize. Cost today is microseconds per call, so this is for meaning (it changes with the flag), not speed.
- `Flag.defender` is derived: the owner when attacked, None for a neutral flag. Active is any attacker. One team's attack flags are a filter over `state.flags`.
- The revealed (bleed) variant comes with step 4: `isBleedFlag` (`realityflags.py:105`) needs area values.
- Why per flag: the game's markers sit on flags, and the time-on-objective analysis asks per flag (is the flag near this player live, does the player attack or defend it).

## Done along the way

- `ALWAYS_CAPTURABLE` (group 99) is commented as likely dead code: no stock AAS layer has a flag in it.
- Tests split: `tests/test_game_state.py` (game state and markers), `tests/test_tickets.py` (ledger only), `tests/test_flag_table.py` (layer match), shared message builders in `tests/streams.py`.
- Worktree: from the step 3 rework on, the work is on branch `flag-table` in the worktree `prdemos-flags` beside the main checkout, with its own `.venv` from `uv sync`, so notebooks keep the editable install on `master`. `git worktree add` and `remove` run outside the sandbox (`.git/worktrees` is read-only in it). Merge into `master` when done, then remove the worktree.

## Decisions to make

- API for active flags: decided 2026-12-16, per flag: `Flag.attackers` and `Flag.defender` (see Step 3 rework).
- How an unknown layer shows: built as None (`Flag.config` and `Flag.attackers`); a known/unknown flag on the round is still open.
- Old demos: decided 2026-12-16, an unknown layer falls back to the last-flag rule; no table per game version.
- Where the stock list comes from: decided 2026-12-16, the script fetches the gallery's level list on each run.
- Bleed amount: the rule also gives the rate (`getDefaultTicketLossPerMin`, area overweight, multiplier). Out of scope unless the ledger needs bleed amounts.
