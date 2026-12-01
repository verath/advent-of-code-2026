import math
import unittest
from collections import Counter
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
INPUT = (SCRIPT_DIR / "input.txt").read_text()
TEST_INPUT = """
57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76
""".strip()


def part1(input_str: str) -> int:
    c = Counter(int(x) for x in input_str.splitlines())
    return math.prod(v[0] for v in c.most_common(3))


def part2(input_str: str) -> int:
    c = Counter(int(x) for x in input_str.splitlines())
    return math.prod(v[0] for v in c.most_common()[:-4:-1])


class Day01Test(unittest.TestCase):
    def test_part1(self) -> None:
        self.assertEqual(part1(TEST_INPUT), 186276)
        self.assertEqual(part1(INPUT), 33712536)

    def test_part2(self) -> None:
        self.assertEqual(part2(TEST_INPUT), 193050)
        self.assertEqual(part2(INPUT), 39373224)


def main() -> None:
    unittest.main(exit=False)
    print("part1:", part1(INPUT))
    print("part2:", part2(INPUT))


if __name__ == "__main__":
    main()
