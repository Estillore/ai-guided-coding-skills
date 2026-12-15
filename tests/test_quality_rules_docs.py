"""The official docs table covers Marcx's daily stack and stays current."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "skills" / "guided-coding" / "references" / "quality-rules.md"

NEW_ROWS = {
    "JavaScript": "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
    "Python": "https://docs.python.org/3/",
    "MySQL": "https://dev.mysql.com/doc/refman/9.7/en/",
    "Tailwind CSS": "https://tailwindcss.com/docs",
    "shadcn/ui": "https://ui.shadcn.com/docs",
    "Docker": "https://docs.docker.com/",
}

EXISTING_ROWS = (
    "**Laravel PHP**",
    "**Laravel Rust**",
    "**Laravel Go**",
    "**Next.js**",
    "**React**",
    "**TypeScript**",
    "**PHP**",
    "**Rust**",
    "**Go**",
)


def docs_section():
    text = RULES.read_text(encoding="utf-8")
    return text.split("## Official Documentation Links", 1)[1]


def table_rows(section):
    rows = {}
    for line in section.splitlines():
        if line.startswith("| **"):
            name = line.split("|")[1].strip().strip("*")
            rows[name] = line
    return rows


class OfficialDocsTableTest(unittest.TestCase):
    def test_new_stack_rows_link_official_docs(self):
        rows = table_rows(docs_section())
        for name, url in NEW_ROWS.items():
            with self.subTest(stack=name):
                self.assertIn(name, rows)
                self.assertIn(url, rows[name])
                cells = [c.strip() for c in rows[name].strip().strip("|").split("|")]
                self.assertEqual(len(cells), 3)
                self.assertTrue(cells[2], f"{name} row has no rule note")

    def test_existing_rows_are_kept(self):
        section = docs_section()
        for row in EXISTING_ROWS:
            with self.subTest(row=row):
                self.assertIn("| " + row + " |", section)

    def test_mysql_and_tailwind_match_the_installed_version(self):
        rows = table_rows(docs_section())
        self.assertIn("server", rows.get("MySQL", "").lower())
        self.assertIn("major", rows.get("Tailwind CSS", "").lower())


class DocsFreshnessRuleTest(unittest.TestCase):
    def test_freshness_rule_checks_installed_version_and_live_docs(self):
        section = docs_section().lower()
        for phrase in (
            "freshness",
            "lockfile",
            "live official docs",
            "over memory",
            "behind the current stable major",
            "do not auto-upgrade",
            "weekly check",
            "opens a pr",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, section)


if __name__ == "__main__":
    unittest.main()
