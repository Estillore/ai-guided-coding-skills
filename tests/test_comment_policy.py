"""guided-coding keeps code comments compact.

The skill must state a compact comment policy, and its example assets must
follow it: few comment lines, and no comments that only restate the code.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "skills" / "guided-coding" / "assets"

# Comment lines may be at most this share of comment + code lines in an example.
MAX_COMMENT_RATIO = 0.10

COMMENT_START = ("//", "/*", "{/*", "--", "#")

# Comments that narrate the example instead of explaining a non-obvious why.
RESTATING = re.compile(
    r"\b(TODO: implement|minimal .* template|replace names|add only|parameterized\b.*$|"
    r"thin handler)",
    re.IGNORECASE,
)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def code_blocks(text, suffix):
    """Return the source lines of an example file (markdown examples: fenced blocks only)."""
    if suffix != ".md":
        return text.splitlines()
    lines, inside = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            inside = not inside
            continue
        if inside:
            lines.append(line)
    return lines


def is_comment(line, suffix):
    s = line.strip()
    if not s.startswith(COMMENT_START):
        return False
    # "#[derive(...)]" and "#[model]" are Rust attributes, not comments.
    return not s.startswith("#[")


class CommentPolicyTest(unittest.TestCase):
    def test_quality_rules_state_a_compact_comment_policy(self):
        text = read("skills/guided-coding/references/quality-rules.md")
        self.assertIn("## Comments", text)
        section = text.split("## Comments", 1)[1].split("\n## ", 1)[0]
        for phrase in (
            "Default to no comment",
            "why",
            "Never narrate",
            "commented-out code",
            "guided-buddy",
        ):
            self.assertIn(phrase, section, phrase)

    def test_coding_skill_points_to_the_comment_policy(self):
        text = read("skills/guided-coding/SKILL.md")
        self.assertIn("## Comments", text)
        self.assertIn("references/quality-rules.md", text)

    def test_decision_log_is_not_written_as_code_comments(self):
        text = read("skills/guided-coding/SKILL.md")
        self.assertNotIn("add one short sentence inline explaining why", text)

    def test_asset_examples_keep_comments_compact(self):
        examples = sorted(p for p in ASSETS.iterdir() if p.is_file())
        self.assertTrue(examples, "no example assets found")
        for path in examples:
            with self.subTest(asset=path.name):
                lines = [
                    ln for ln in code_blocks(path.read_text(encoding="utf-8"), path.suffix)
                    if ln.strip() and ln.strip() != "<?php"
                ]
                comments = [ln for ln in lines if is_comment(ln, path.suffix)]
                ratio = len(comments) / len(lines) if lines else 0
                self.assertLessEqual(
                    ratio, MAX_COMMENT_RATIO,
                    "%s: %d comment lines of %d (%.2f)" % (path.name, len(comments), len(lines), ratio),
                )
                for ln in comments:
                    self.assertNotRegex(ln.strip().lstrip("/-{#* "), RESTATING, path.name)


if __name__ == "__main__":
    unittest.main()
