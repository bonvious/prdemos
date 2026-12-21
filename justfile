test *args:
    uv run pytest {{args}}

test-v *args:
    uv run pytest -v {{args}}

check: lint-actions
    uv run ty check
    uv run ruff check
    uv run ruff format --check

check-fix:
    uv run ty check --fix
    -uv run ruff check --fix
    uv run ruff format

quality: check-fix test

# Build the wheel and sdist into dist/
build:
    uv build

# Bump the version: just bump patch|minor|major
bump PART:
    uv version --bump {{PART}}

# Serve the docs site locally with live reload
docs:
    uv run --group docs zensical serve

# Build the docs site into site/
docs-build:
    uv run --group docs zensical build --clean

pin-actions:
    uvx gha-update
# zizmor runs its online audits when a GitHub token is at hand, else offline
lint-actions:
    #!/usr/bin/env bash
    set -euo pipefail
    uv run actionlint
    token="${GH_TOKEN:-$(gh auth token 2>/dev/null || true)}"
    if [ -n "$token" ]; then export GH_TOKEN="$token"; else unset GH_TOKEN; fi
    uv run zizmor .github/workflows
