---
name: aoc-day
description: Set up, refresh and submit Advent of Code 2026 puzzles in this repo. Use when asked to set up / start today's (or a given) day, create the day folder, fetch the puzzle description or input, fetch part 2, or submit an answer for part 1 or part 2.
---

# Advent of Code day workflow

All network access goes through the helper script [scripts/aoc.py](scripts/aoc.py) (stdlib only).
Always run Python through uv so the version pinned in `.python-version` is used, and run from the repository root:

```
uv run python .claude/skills/aoc-day/scripts/aoc.py <command> [args]
```

| Command | What it does |
| --- | --- |
| `setup [DAY]` | Creates `dayN/` with `README.md` (title, link and accepted answers only), `input.txt`, a `.gitignore` excluding `input.txt` (puzzle inputs must never be committed) and a `dayN.py` skeleton, and adds `dayN` to the uv workspace (`uv init --bare dayN`, which creates `dayN/pyproject.toml` and adds it to `[tool.uv.workspace].members` in the root `pyproject.toml`). Existing files are kept. |
| `refresh [DAY]` | Re-downloads the puzzle and refreshes `dayN/README.md` (e.g. to get part 2). |
| `submit DAY PART ANSWER` | Submits an answer and prints the response plus a `RESULT:` line. On a correct answer it also refreshes the README and prints the new puzzle text. |

`DAY` defaults to today's puzzle (puzzles unlock at midnight US Eastern). If the user names a day, pass it explicitly.

## Hands off the solution

Never change the solution code (`part1`/`part2` bodies or any logic) and never give hints, approaches or suggestions about solving or fixing it, unless the user explicitly asks. Only set up the skeleton, tests and example values. When tests fail or a submission is wrong, just report the outcome (and when a solution is wrong, don't diagnose it unasked).

## Puzzle text and copyright

Never write the puzzle text into the repository (the README only holds the title, link and answers). `setup`, `refresh` and a correct `submit` print the text to stdout between `PUZZLE TEXT` markers. Present the story and the task to the user in the chat, then work from it (e.g. for the example input and answer).

## Dependencies (uv workspace)

The repository root `pyproject.toml` is a uv workspace, and every day is a member with its own `dayN/pyproject.toml`. All members share one lockfile and one `.venv`.
- Shared dependency for all days: `uv add <pkg>` from the repository root.
- Dependency only needed by one day: `uv add --package dayN <pkg>`.
- Never edit `members` by hand. `setup` registers new days.
- Run solutions with `uv run --all-packages dayN/dayN.py` so both shared and per-day dependencies are installed.

## Session cookie

The script needs the user's adventofcode.com session cookie, read from the `AOC_SESSION` environment variable or from `.env` in the repository root (`AOC_SESSION=<cookie>`, see `.env.example`).
If the script reports that `AOC_SESSION` is missing or invalid, stop and ask the user to put it in `.env` themselves (copy the `session` cookie value from browser dev tools on adventofcode.com). Never print, log or commit the cookie, and don't read `.env`.

## Setting up a day

1. Run `setup [DAY]`.
2. Read the puzzle text printed between the `PUZZLE TEXT` markers and fill in the tests in `dayN/dayN.py`:
   - Put the example input from the description in `TEST_INPUT` (exact content, keep the `.strip()`).
   - Put the example's expected answer in `test_part1` (`self.assertEqual(part1(TEST_INPUT), <answer>)`). The answer is usually the last highlighted value in the example explanation.
   - If the example uses a parameter that differs from the real input (e.g. "after 10 steps" vs. 1000 for the real input), add that parameter to `part1` and pass the example value in the test and the real value in `main()`.
   - If there are several separate examples, add one assertion per example (use extra `TEST_INPUT_<n>` constants as needed).
3. Leave `part1`/`part2` bodies as `return 0`. Don't implement the solution unless the user asks.
4. Keep `test_part2` skipped with `@unittest.skip(...)` until part 2 is available.

The skeleton looks like this:

```python
import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
INPUT = (SCRIPT_DIR / "input.txt").read_text()
TEST_INPUT = """
<example input>
""".strip()


def part1(input_str: str) -> int:
    return 0


def part2(input_str: str) -> int:
    return 0


class Day01Test(unittest.TestCase):
    def test_part1(self) -> None:
        self.assertEqual(part1(TEST_INPUT), <example answer>)

    @unittest.skip("Part 2 not available yet")
    def test_part2(self) -> None:
        self.assertEqual(part2(TEST_INPUT), 0)


def main() -> None:
    unittest.main(exit=False)
    print("part1:", part1(INPUT))
    print("part2:", part2(INPUT))


if __name__ == "__main__":
    main()
```

## Submitting an answer

1. Run `uv run --all-packages dayN/dayN.py`. It runs the tests and prints `part1: ...` and `part2: ...`.
2. Make sure the example test for that part passes. If it fails, tell the user and don't submit. Wrong answers lock submissions for a while.
3. Submit the printed value with `submit DAY PART ANSWER`.
4. Act on the `RESULT:` line:
   - `correct`: add an assertion for the real answer to the test, like `self.assertEqual(part1(INPUT), <answer>)`, so later refactors stay verified. After part 1, always continue with "Fetching part 2" right away (the puzzle text for part 2 was printed by `submit`) and set up part 2 in the day file without being asked.
   - `incorrect`: report the response (it may say too high or too low) and the wait time. Don't resubmit automatically.
   - `rate limited`: report how long to wait.
   - `already solved or not unlocked`: run `refresh` and check the printed puzzle text and README for the accepted answer.

## Fetching part 2

Part 2 only appears after part 1 is solved. `submit` refreshes automatically; otherwise run `refresh [DAY]`.
Then update `dayN/dayN.py`:
- Remove the `@unittest.skip` decorator from `test_part2`.
- Fill in the part 2 expected example answer. If part 2 uses a different example input, add it as `TEST_INPUT_2` and use that.
- Leave `part2` as `return 0` unless the user asks for a solution.
