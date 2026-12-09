test *args:
    uv run pytest {{args}}

test-v *args:
    uv run pytest -v {{args}}

check:
    uv run ty check
    uv run ruff check
    uv run ruff format --check

check-fix:
    -uv run ruff check --fix
    uv run ruff format

quality: check-fix test
