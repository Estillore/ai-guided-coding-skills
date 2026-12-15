"""Eval scenario IDs must be unique within each skill's scenarios file."""
import re
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADING = re.compile(r"^###\s+([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+):")


class ScenarioIdTest(unittest.TestCase):
    def test_scenario_ids_are_unique_per_file(self):
        files = sorted(ROOT.glob("skills/*/evals/scenarios.md"))
        self.assertTrue(files)
        for path in files:
            ids = [m.group(1) for line in path.read_text(encoding="utf-8").splitlines()
                   if (m := HEADING.match(line))]
            dupes = sorted(i for i, n in Counter(ids).items() if n > 1)
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertEqual(dupes, [], "duplicate scenario IDs")


if __name__ == "__main__":
    unittest.main()
