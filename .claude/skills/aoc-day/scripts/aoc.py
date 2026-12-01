#!/usr/bin/env python3
"""Advent of Code helper: set up a day, refresh its description and submit answers.

Usage:
    python aoc.py setup   [DAY]
    python aoc.py refresh [DAY]
    python aoc.py submit  DAY PART ANSWER

DAY defaults to today's puzzle (December, US Eastern time).
The session cookie is read from the AOC_SESSION environment variable, or from a
`.env` file in the repository root containing `AOC_SESSION=<cookie>`.
Uses only the Python standard library so it works the same on Linux, macOS and Windows.
"""

import argparse
import datetime
import html
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

YEAR = 2026
BASE_URL = "https://adventofcode.com"
REPO_ROOT = Path(__file__).resolve().parents[4]
ENV_FILE = REPO_ROOT / ".env"
DEFAULT_USER_AGENT = f"advent-of-code-{YEAR} day setup script (Python urllib)"
# Puzzles unlock at midnight US Eastern (UTC-5).
PUZZLE_TZ = datetime.timezone(datetime.timedelta(hours=-5))

PY_TEMPLATE = '''import unittest
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
INPUT = (SCRIPT_DIR / "input.txt").read_text()
TEST_INPUT = """
""".strip()


def part1(input_str: str) -> int:
    return 0


def part2(input_str: str) -> int:
    return 0


class Day{day:02d}Test(unittest.TestCase):
    def test_part1(self) -> None:
        self.assertEqual(part1(TEST_INPUT), 0)

    @unittest.skip("Part 2 not available yet")
    def test_part2(self) -> None:
        self.assertEqual(part2(TEST_INPUT), 0)


def main() -> None:
    unittest.main(exit=False)
    print("part1:", part1(INPUT))
    print("part2:", part2(INPUT))


if __name__ == "__main__":
    main()
'''


def load_env() -> dict[str, str]:
    env: dict[str, str] = {}
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key.startswith("export "):
                key = key[len("export ") :].strip()
            env[key] = value.strip().strip("'\"")
    env.update({k: v for k, v in os.environ.items() if k.startswith("AOC_")})
    return env


ENV = load_env()


def session_cookie() -> str:
    cookie = ENV.get("AOC_SESSION", "").strip()
    if not cookie:
        sys.exit(
            "error: AOC_SESSION is not set.\n"
            f"Add `AOC_SESSION=<cookie>` to {ENV_FILE} or set it as an environment variable.\n"
            "Get the value from the `session` cookie on adventofcode.com (browser dev tools)."
        )
    return cookie


def request(path: str, data: dict[str, str] | None = None) -> str:
    headers = {
        "Cookie": f"session={session_cookie()}",
        "User-Agent": ENV.get("AOC_USER_AGENT") or DEFAULT_USER_AGENT,
    }
    body = None
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(BASE_URL + path, data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        hint = ""
        if err.code in (400, 500):
            hint = " (the session cookie is probably invalid or expired)"
        elif err.code == 404:
            hint = " (the puzzle is probably not unlocked yet)"
        sys.exit(f"error: {err.code} {err.reason} for {BASE_URL + path}{hint}")


class MarkdownConverter(HTMLParser):
    """Converts the small HTML subset used in puzzle descriptions to Markdown."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.in_pre = False
        self.in_code = False
        self.list_depth = 0
        self.href: str | None = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "h2":
            self.out.append("\n## ")
        elif tag == "p":
            self.out.append("\n")
        elif tag == "pre":
            self.in_pre = True
            self.out.append("\n```\n")
        elif tag == "code" and not self.in_pre:
            self.in_code = True
            self.out.append("`")
        elif tag == "em" and not (self.in_pre or self.in_code):
            self.out.append("**")
        elif tag in ("ul", "ol"):
            self.list_depth += 1
            self.out.append("\n")
        elif tag == "li":
            self.out.append("  " * (self.list_depth - 1) + "- ")
        elif tag == "a":
            self.href = urllib.parse.urljoin(BASE_URL, attrs.get("href") or "")
            self.out.append("[")
        elif tag == "br":
            self.out.append("  \n")

    def handle_endtag(self, tag):
        if tag in ("h2", "p"):
            self.out.append("\n")
        elif tag == "pre":
            self.in_pre = False
            if not self.out[-1].endswith("\n"):
                self.out.append("\n")
            self.out.append("```\n")
        elif tag == "code" and not self.in_pre:
            self.in_code = False
            self.out.append("`")
        elif tag == "em" and not (self.in_pre or self.in_code):
            self.out.append("**")
        elif tag in ("ul", "ol"):
            self.list_depth -= 1
        elif tag == "li":
            self.out.append("\n")
        elif tag == "a":
            self.out.append(f"]({self.href})")
            self.href = None

    def handle_data(self, data):
        if not self.in_pre:
            data = re.sub(r"\s+", " ", data)
            if data == " " and (not self.out or self.out[-1].endswith("\n")):
                return
        self.out.append(data)

    def markdown(self) -> str:
        text = "".join(self.out)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip() + "\n"


def html_to_markdown(fragment: str) -> str:
    conv = MarkdownConverter()
    conv.feed(fragment)
    conv.close()
    return conv.markdown()


def parse_puzzle(page: str) -> tuple[str, list[str]]:
    """Return the puzzle description as markdown and the accepted answers."""
    articles = re.findall(r"<article[^>]*>(.*?)</article>", page, re.DOTALL)
    if not articles:
        sys.exit("error: could not find the puzzle description on the page")
    answers = [
        html.unescape(a)
        for a in re.findall(r"<p>Your puzzle answer was <code>(.*?)</code>", page)
    ]
    description = "\n".join(html_to_markdown(article) for article in articles)
    description = re.sub(r"^## --- (.*?) ---", r"# \1", description, count=1)
    description = description.replace("## --- Part Two ---", "## Part Two")
    return description.strip(), answers


def build_readme(day: int, page: str) -> str:
    """The README only holds the title, link and answers, not the puzzle text."""
    description, answers = parse_puzzle(page)
    title = (
        description.splitlines()[0] if description.startswith("# ") else f"# Day {day}"
    )
    lines = [title, "", f"<{BASE_URL}/{YEAR}/day/{day}>"]
    for part, answer in enumerate(answers, start=1):
        lines += ["", f"Part {part} answer: `{answer}`"]
    return "\n".join(lines) + "\n"


def resolve_day(day: int | None) -> int:
    if day is None:
        today = datetime.datetime.now(PUZZLE_TZ).date()
        if today.year != YEAR or today.month != 12:
            sys.exit(
                f"error: it is not December {YEAR}, please specify the day explicitly"
            )
        day = today.day
    if not 1 <= day <= 25:
        sys.exit(f"error: invalid day {day}")
    return day


def day_dir(day: int) -> Path:
    return REPO_ROOT / f"day{day}"


def write_readme(day: int, page: str | None = None) -> None:
    if page is None:
        page = request(f"/{YEAR}/day/{day}")
    readme = day_dir(day) / "README.md"
    readme.write_text(build_readme(day, page), encoding="utf-8")
    parts = "part 1 and part 2" if 'id="part2"' in page else "part 1 only"
    print(f"wrote {readme} ({parts})")
    # Printed for the agent to relay in chat, deliberately not stored in the repo.
    print("\n===== PUZZLE TEXT (show in chat, do not write to files) =====")
    print(parse_puzzle(page)[0])
    print("===== END PUZZLE TEXT =====")


def cmd_setup(args) -> None:
    day = resolve_day(args.day)
    folder = day_dir(day)
    input_file = folder / "input.txt"

    # Download everything before writing so a failure doesn't leave a half-created day.
    page = request(f"/{YEAR}/day/{day}")
    puzzle_input = None if input_file.exists() else request(f"/{YEAR}/day/{day}/input")

    folder.mkdir(exist_ok=True)
    write_readme(day, page)

    if puzzle_input is None:
        print(f"kept existing {input_file}")
    else:
        input_file.write_text(puzzle_input, encoding="utf-8")
        print(f"wrote {input_file}")

    gitignore = folder / ".gitignore"
    if gitignore.exists():
        print(f"kept existing {gitignore}")
    else:
        gitignore.write_text("input.txt\n", encoding="utf-8")
        print(f"wrote {gitignore}")

    py_file = folder / f"day{day}.py"
    if py_file.exists():
        print(f"kept existing {py_file}")
    else:
        py_file.write_text(PY_TEMPLATE.format(day=day), encoding="utf-8")
        print(f"wrote {py_file}")

    add_workspace_member(day)


def add_workspace_member(day: int) -> None:
    if (day_dir(day) / "pyproject.toml").exists():
        print(f"day{day} already has a pyproject.toml")
        return
    uv = shutil.which("uv")
    if uv is None:
        sys.exit(
            "error: `uv` not found on PATH, install it from https://docs.astral.sh/uv/"
        )
    # Inside the workspace, `uv init` also adds the directory to [tool.uv.workspace].members.
    subprocess.run(
        [uv, "init", "--bare", "--vcs", "none", "--name", f"day{day}", f"day{day}"],
        cwd=REPO_ROOT,
        check=True,
    )


def cmd_refresh(args) -> None:
    day = resolve_day(args.day)
    if not day_dir(day).is_dir():
        sys.exit(f"error: {day_dir(day)} does not exist, run setup first")
    write_readme(day)


def cmd_submit(args) -> None:
    day = resolve_day(args.day)
    page = request(
        f"/{YEAR}/day/{day}/answer", {"level": str(args.part), "answer": args.answer}
    )
    match = re.search(r"<article[^>]*>(.*?)</article>", page, re.DOTALL)
    message = html_to_markdown(match.group(1)) if match else page
    print(message.strip())

    if "That's the right answer" in message:
        print("RESULT: correct")
        if day_dir(day).is_dir():
            write_readme(day)
    elif "You don't seem to be solving the right level" in message:
        print("RESULT: already solved or not unlocked")
    elif "You gave an answer too recently" in message:
        print("RESULT: rate limited")
    else:
        print("RESULT: incorrect")


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Advent of Code {YEAR} helper")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser(
        "setup",
        help="create dayN/ with README.md, input.txt, dayN.py and add it to the uv workspace",
    )
    p.add_argument("day", type=int, nargs="?")
    p.set_defaults(func=cmd_setup)

    p = sub.add_parser("refresh", help="re-fetch README.md (e.g. to get part 2)")
    p.add_argument("day", type=int, nargs="?")
    p.set_defaults(func=cmd_refresh)

    p = sub.add_parser("submit", help="submit an answer")
    p.add_argument("day", type=int)
    p.add_argument("part", type=int, choices=(1, 2))
    p.add_argument("answer")
    p.set_defaults(func=cmd_submit)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
