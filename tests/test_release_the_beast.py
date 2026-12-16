"""Contracts for guided-release-the-beast session orchestrator."""
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "guided-release-the-beast"
AGENT = ROOT / "agents" / "opencode" / "guided-release-the-beast.md"

FAMILY_SKILLS = (
    "guided-buddy",
    "guided-docs",
    "guided-frontend",
    "guided-plan",
    "guided-tdd",
    "guided-coding",
    "guided-refactoring",
    "guided-review",
    "guided-verify",
    "guided-infra",
)

DETECT_SIGNALS = (
    "request type",
    "Language / framework",
    "UI surface",
    "Mobile",
    "Database",
    "Tests",
    "Web app",
    "Infra / growth",
    "Railway",
    "Teaching intent",
    "Host capabilities",
    "Project memory",
    "Docs freshness",
    "Code health",
    "Architecture improvement",
    "DETECT:",
    "skills.engaged",
    "code.health",
    "arch:",
    "infra.needs_approval",
)

HEALTH_FINDINGS = (
    "Duplication",
    "dead code",
    "Oversized",
    "Tangled responsibilities",
    "Layering",
    "Tight coupling",
    "Missing or weak tests",
    "Database design",
)

RAILWAY_CHECKS = (
    "railway.json",
    "railway.toml",
    "Health checks",
    "Env var completeness",
    "Migrations on deploy",
    "Worker / cron",
    "Restart policy",
    "cost waste",
    "exposed DB proxy",
    "Staging vs production",
    "Backups",
)

MEMORY_CONTRACT = (
    "Replace the `## Guided` section of `AGENTS.md`. "
    "Create `docs/guided-memory.md` only when `AGENTS.md` is absent. "
    "Overwrite `docs/plans/current.json`. "
    "Do not write `docs/plans/<slug>.json`."
)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class ReleaseTheBeastContractTest(unittest.TestCase):
    def test_skill_and_agent_exist(self):
        self.assertTrue((SKILL / "SKILL.md").is_file())
        self.assertTrue((SKILL / "references" / "detection.md").is_file())
        self.assertTrue((SKILL / "references" / "playbooks.md").is_file())
        self.assertTrue((SKILL / "references" / "principles.md").is_file())
        self.assertTrue((SKILL / "evals" / "scenarios.md").is_file())
        self.assertTrue(AGENT.is_file())

    def test_frontmatter_host_parity(self):
        lines = read("skills/guided-release-the-beast/SKILL.md").splitlines()
        self.assertEqual(lines[0], "---")
        self.assertEqual(lines[1], "name: guided-release-the-beast")
        self.assertTrue(lines[2].startswith("description: "))
        description = lines[2][len("description: "):]
        self.assertEqual(lines[3], "---")
        self.assertLessEqual(len(description), 1024)
        self.assertNotRegex(description, r":\s")
        self.assertIn("Codex", description)
        self.assertIn("DeepSeek Harness", description)
        self.assertIn("dsh", description)

    def test_exclusive_trigger_and_done_gate(self):
        text = read("skills/guided-release-the-beast/SKILL.md")
        self.assertIn("Session orchestrator only.", text)
        self.assertIn("## Done gate", text)
        self.assertIn("docs/family-contract.md", text)
        self.assertIn(MEMORY_CONTRACT, text)
        self.assertIn("## Semantic retrieval (capability-aware)", text)

    def test_owns_every_guided_family_skill(self):
        skill = read("skills/guided-release-the-beast/SKILL.md")
        detection = read(
            "skills/guided-release-the-beast/references/detection.md"
        )
        combined = skill + "\n" + detection
        for name in FAMILY_SKILLS:
            with self.subTest(skill=name):
                self.assertIn("`%s`" % name, combined)

    def test_detection_covers_required_signals(self):
        text = read(
            "skills/guided-release-the-beast/references/detection.md"
        ).lower()
        for signal in DETECT_SIGNALS:
            with self.subTest(signal=signal):
                self.assertIn(signal.lower(), text)

    def test_code_health_and_architecture_detection(self):
        text = read(
            "skills/guided-release-the-beast/references/detection.md"
        )
        for phrase in HEALTH_FINDINGS:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        self.assertIn("guided-refactoring", text)
        self.assertIn("blast radius", text.lower())
        self.assertIn("recommendations", text.lower())
        self.assertIn("Architecture improvement need", text)

    def test_railway_infra_detection_and_approval_gate(self):
        detection = read(
            "skills/guided-release-the-beast/references/detection.md"
        )
        skill = read("skills/guided-release-the-beast/SKILL.md")
        playbooks = read(
            "skills/guided-release-the-beast/references/playbooks.md"
        )
        for phrase in RAILWAY_CHECKS:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, detection)
        for blob in (detection, skill, playbooks):
            self.assertIn("pause", blob.lower())
            self.assertIn("approval", blob.lower())
        self.assertIn("Never deploy to production", detection)
        self.assertIn("never rotate secrets", detection.lower())
        self.assertIn("public database proxy", detection.lower())
        self.assertIn("never print secret values", detection.lower())

    def test_exit_is_rapid_pass_not_skip(self):
        text = read("skills/guided-release-the-beast/SKILL.md")
        self.assertIn("RAPID: PASS", text)
        self.assertIn("SKIP", text)
        self.assertIn("not a pass", text.lower())
        self.assertIn("max-3", text.lower())

    def test_buddy_never_overridden(self):
        text = read("skills/guided-release-the-beast/SKILL.md")
        self.assertIn("Never override buddy", text)
        self.assertIn("guided-buddy", text)

    def test_principles_and_playbooks_adapted(self):
        principles = read(
            "skills/guided-release-the-beast/references/principles.md"
        )
        playbooks = read(
            "skills/guided-release-the-beast/references/playbooks.md"
        )
        for phrase in (
            "Attack the premise",
            "Subtract before you add",
            "Model the domain",
            "Prove it works",
            "Encode lessons in structure",
            "Experience first",
        ):
            self.assertIn(phrase, principles)
        for phrase in (
            "## Bug fix",
            "## Prototype",
            "## Perf",
            "## Infra",
            "## Open a PR",
            "## Pause safely",
            "failing test",
        ):
            self.assertIn(phrase, playbooks)

    def test_opencode_primary_contract(self):
        text = AGENT.read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^mode: primary$")
        self.assertRegex(text, r"(?m)^  edit: allow$")
        self.assertRegex(text, r"(?m)^  bash: allow$")
        self.assertRegex(text, r"(?m)^  lsp: allow$")
        self.assertIn("## Agent loop", text)
        self.assertIn("## Delegation policy", text)
        self.assertIn("## Phase boundary", text)
        self.assertIn("Intake detection", text)
        self.assertIn("guided-test-design: allow", text)
        self.assertIn("guided-reviewer: allow", text)
        self.assertIn("guided-architect: allow", text)
        self.assertIn("Railway", text)

    def test_family_contract_and_routing_list_beast(self):
        contract = read("docs/family-contract.md")
        self.assertIn("guided-release-the-beast", contract)
        self.assertIn("Session orchestrator exception", contract)
        codex = read("agents/codex/AGENTS.md")
        dsh = read("agents/dsh/AGENTS.md")
        self.assertIn("$guided-release-the-beast", codex)
        self.assertIn("/guided-release-the-beast", dsh)
        readme = read("README.md")
        self.assertIn("guided-release-the-beast", readme)
        self.assertIn("Release the beast", readme)

    def test_evals_cover_detection_and_railway(self):
        scenarios = read(
            "skills/guided-release-the-beast/evals/scenarios.md"
        )
        self.assertIn("**Required**", scenarios)
        self.assertIn("**Forbidden**", scenarios)
        self.assertIn("RTB-06", scenarios)
        self.assertIn("RTB-07", scenarios)
        self.assertIn("DETECT", scenarios)
        self.assertIn("Railway", scenarios)

    def test_sibling_skills_hand_off_to_beast(self):
        for name in FAMILY_SKILLS:
            text = read("skills/%s/SKILL.md" % name)
            with self.subTest(skill=name):
                self.assertIn("guided-release-the-beast", text)


if __name__ == "__main__":
    unittest.main()
