# Advent of Code 2026

https://adventofcode.com/2026/

## Setup

1. Install [uv](https://docs.astral.sh/uv/). The Python version is pinned in `.python-version`.
2. Run `uv sync --all-packages`.
3. Copy `.env.example` to `.env` and set `AOC_SESSION` to the `session` cookie from adventofcode.com.

Ask the agent to set up today's day (skill: [aoc-day](.claude/skills/aoc-day/SKILL.md))

The repo is a uv workspace where each `dayN/` is a member. Add shared dependencies with `uv add <pkg>` and dependencies for a single day with `uv add --package dayN <pkg>`.

## Development

- Lint: `uv run ruff check` (add `--fix` to autofix)
- Format: `uv run ruff format`
- Type check: `uv run ty check`
- Test: `uv run pytest`
