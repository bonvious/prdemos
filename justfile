# Run the tests; extra arguments go to pytest: just test -k kill
test *args:
    uv run pytest {{args}}

# Run the tests verbosely
test-v *args:
    uv run pytest -v {{args}}

# Check workflows, types, lint and format, changing nothing
check: lint-actions
    uv run ty check
    uv run ruff check
    uv run ruff format --check

# Fix types, lint and format where possible
check-fix:
    uv run ty check --fix
    -uv run ruff check --fix
    uv run ruff format

# Fix what can be fixed, then test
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

# Update the workflows' actions to their latest releases, pinned by commit
pin-actions:
    uvx gha-update

# Lint the workflows; zizmor's online audits run only with a GitHub token at hand
lint-actions:
    #!/usr/bin/env bash
    set -euo pipefail
    uv run actionlint
    token="${GH_TOKEN:-$(gh auth token 2>/dev/null || true)}"
    if [ -n "$token" ]; then export GH_TOKEN="$token"; else unset GH_TOKEN; fi
    uv run zizmor .github/workflows
