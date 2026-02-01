test *args:
    uv run pytest {{args}}

test-v *args:
    uv run pytest -v {{args}}

explore:
    uv run python -i explore_demo.py
