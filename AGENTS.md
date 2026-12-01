# Agent instructions

- Do not add a `Co-authored-by` trailer to commit messages.
- Before committing, run all checks and make sure they pass: `uv run ruff check .`, `uv run ruff format --check .`, `uv run ty check` and `uv run pytest`.
- Use the current day as the commit message, e.g. `day1`, unless told otherwise.
