test *args:
    uv run pytest {{args}}

test-v *args:
    uv run pytest -v {{args}}

lint:
    uv run ruff check
    uv run ruff format --check

lint-fix:
    -uv run ruff check --fix
    uv run ruff format
