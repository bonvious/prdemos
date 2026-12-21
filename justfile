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
lint-actions:
    uv run actionlint
    uv run zizmor .github/workflows
