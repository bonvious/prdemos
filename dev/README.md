# Development

Docs for working on prdemos. User docs are in `docs/` and build into the site.

Rule: dev docs only say what the code does not show. The why behind a design, facts about the game and the tracker that the code relies on, measurements, dead ends. Never a tour of modules, a list of classes or a restatement of a docstring: those go stale and the code already says it.

## Setup

```bash
uv sync
just test
```

`just test-v` runs the tests verbosely. Extra arguments go straight to pytest, for example `just test -k kill`. `just quality` fixes lint and format, then tests. `just docs` serves the docs site locally.

## Releasing

```bash
just bump patch
just build
```

`just bump` takes `major`, `minor` or `patch` and changes the version in `pyproject.toml`. `just build` writes the wheel and sdist into `dist/`.

## Scripts

- `uv run python scripts/bench_read.py DEMO` times `prd.read()` over a full demo file.
- `uv run python scripts/extract_fixture.py DEMO` cuts the first 50 messages of a demo into `tests/fixtures/small.PRdemo`, replacing the current test fixture.

`scripts/spikes/` holds one-off measurements behind the facts and decisions in `dev/` and `issues/`. A spike records the code as it was when it ran and may stop working once that code changes, so `just check` lints spikes but does not type-check them.

## Files

- `architecture.md`: how the parser and the game state are built, and why.
- `facts.md`: measured facts about demos that the code relies on.
- `ticket-cases.md`: when the ledger can pair a ticket with the status change behind it.
- `notes.md`: the maintainer's own notes.
- `../issues/`: the issue log, see its README.
