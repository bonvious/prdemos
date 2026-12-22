# Development

Docs for working on prdemos. User docs are in `docs/` and build into the site.

Rule: dev docs only say what the code does not show. The why behind a design, facts about the game and the tracker that the code relies on, measurements, dead ends. Never a tour of modules, a list of classes or a restatement of a docstring: those go stale and the code already says it.

User docs stay minimal: only what users need that a docstring can't say. Where a fact goes:

- Docstring: what the API gives and when it is wrong, one sentence per limit.
- `facts.md`: facts about the game and the tracker, with status and evidence.
- Code comment: the game source line a rule comes from.

## Setup

```bash
uv sync
just test
```

`just --list` shows the other tasks.

## Releasing

```bash
just bump patch
git commit -am "Bump version"
git tag "v$(uv version --short)"
git push origin master "v$(uv version --short)"
```

CI checks and builds the tag, then waits: approve the `pypi` deployment in the run to publish. The docs site deploys from the same tag.

## Spikes

`scripts/spikes/` holds one-off measurements behind the facts and decisions in `dev/` and `issues/`. A spike records the code as it was when it ran and may stop working once that code changes, so `just check` lints spikes but does not type-check them.
