"""Skill text, OpenCode agents, and Zed profiles must describe one phase.

These checks fail when a slash skill tells the model to do something the
matching agent permission or Zed profile cannot do, or the reverse.
"""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

MEMORY_SKILLS = (
    "guided-plan",
    "guided-coding",
    "guided-tdd",
    "guided-review",
    "guided-docs",
    "guided-refactoring",
    "guided-verify",
    "guided-infra",
    "guided-release-the-beast",
)

# Sentences that append a growing memory block into the always-on file.
MEMORY_WRITE_FORBIDDEN = (
    "Project Memory section in `AGENTS.md`",
    "Project Memory section to `AGENTS.md`",
    "Prefer writing into `AGENTS.md`",
    "update findings that become permanent conventions into `AGENTS.md`",
    "Update memory into `AGENTS.md`",
    "Update project memory into `AGENTS.md`",
    "Update project knowledge into `AGENTS.md`",
    "prefer `AGENTS.md` when running in OpenCode",
    "prefer a Project Memory section in `AGENTS.md`",
    "Prefer updating `AGENTS.md`",
)

# One write rule. The slug path may appear only inside this sentence.
MEMORY_CONTRACT = (
    "Replace the `## Guided` section of `AGENTS.md`. "
    "Create `docs/guided-memory.md` only when `AGENTS.md` is absent. "
    "Overwrite `docs/plans/current.json`. "
    "Do not write `docs/plans/<slug>.json`."
)

# Write instructions that open a second memory or plan path.
MEMORY_PATH_FORBIDDEN = (
    "docs/plans/*.json",
    "validate-plan docs/plans/<slug>.json",
    "update `docs/guided-memory.md`",
    "Update `docs/guided-memory.md`",
    "updating `docs/guided-memory.md`",
    "Record facts in `docs/guided-memory.md`",
    "names `docs/guided-memory.md`",
)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class HostContractConsistencyTest(unittest.TestCase):
    def test_project_memory_is_a_dedicated_file(self):
        for skill in MEMORY_SKILLS:
            text = read("skills/%s/SKILL.md" % skill)
            with self.subTest(skill=skill):
                self.assertIn(MEMORY_CONTRACT, text)
                for phrase in MEMORY_WRITE_FORBIDDEN + MEMORY_PATH_FORBIDDEN:
                    self.assertNotIn(phrase, text)
        readme = read("README.md")
        self.assertIn(MEMORY_CONTRACT, readme)
        self.assertNotIn("docs/plans/*.json", readme)

    def test_plan_stops_and_zed_plan_profile_does_not_require_the_gate(self):
        text = read("skills/guided-plan/SKILL.md")
        self.assertIn(
            "Stop after the plan. Do not implement and do not invoke "
            "another guided phase.",
            text,
        )
        self.assertIn(
            "On the Zed Guided Plan profile, deliver the plan in chat and "
            "stop. That profile cannot write files or run a terminal, so it "
            "does not run validate-plan.",
            text,
        )
        self.assertIn(
            "When the host can write `docs/plans/current.json` and run a shell, "
            "write the Plan IR and run validate-plan until it prints "
            "`PLAN IR: PASS`.",
            text,
        )
        self.assertNotIn("docs/plans/*.json", text)
        self.assertNotIn("validate-plan docs/plans/<slug>.json", text)
        self.assertNotIn("without waiting", text)
        self.assertNotIn("proceed directly to `guided-coding`", text)
        self.assertNotIn(
            "Editing the codebase or creating files without explicit request",
            text,
        )

    def test_alias_skills_are_not_installed(self):
        self.assertFalse((ROOT / "skills" / "guided-planner").exists())
        self.assertFalse((ROOT / "skills" / "guided-code-reviewer").exists())
        agent = read("agents/guided-planner.json")
        self.assertIn("skills/guided-plan/SKILL.md", agent)
        self.assertNotIn("skills/guided-planner/SKILL.md", agent)

    def test_tdd_skill_writes_and_runs(self):
        text = read("skills/guided-tdd/SKILL.md")
        self.assertIn("Write the failing test to disk and run it.", text)
        self.assertNotIn(
            "Never run `Write`, `Edit`, or create files yourself.", text
        )
        self.assertNotIn("human must type", text)

    def test_coding_skill_matches_opencode_and_zed_hosts(self):
        text = read("skills/guided-coding/SKILL.md")
        self.assertIn("Manual Mode is `guided-buddy`.", text)
        self.assertIn("references/quality-rules.md", text)
        self.assertNotIn("## Quality Layer", text)
        self.assertNotIn("the `guided` agent", text)
        self.assertNotIn("the human should type", text)
        self.assertNotIn("| **Build** |", text)
        self.assertIn("`guided-coding`", text)
        self.assertIn("`guided-test-design`", text)

    def test_design_lane_classifies_the_surface_and_stays_out_of_skills(self):
        coding = read("skills/guided-coding/SKILL.md")
        contract = read("docs/family-contract.md")
        self.assertIn(
            "Optional external design packs may still be installed in the app "
            "repo. `guided-frontend` owns the design decision inside the family.",
            contract,
        )
        for phrase in (
            "An existing design pattern on the touched UI wins over both presets.",
            "minimal and readable",
            "entrance fades",
            "A web app does not gain scroll-pinned scenes or a new GSAP dependency.",
            "A missing skill leaves the preset in place.",
            "ui-ux-pro-max",
            "design-taste-frontend",
            "emil-design-eng",
            "gsap-core",
            "impeccable",
            "website-to-hyperframes",
            "ui.surface: existing | webapp | website",
            "load one design skill for this pass",
            "keep the lines already there",
        ):
            self.assertIn(phrase, coding, phrase)
        self.assertNotIn("then `design-taste-frontend`", coding)
        frontend = read("skills/guided-frontend/SKILL.md")
        self.assertIn("Design the UI surface before implementation.", frontend)
        names = sorted(
            p.name for p in (ROOT / "skills").iterdir()
            if p.is_dir() and not p.name.startswith((".", "_"))
        )
        self.assertEqual(
            names,
            [
                "guided-buddy",
                "guided-coding",
                "guided-docs",
                "guided-frontend",
                "guided-infra",
                "guided-plan",
                "guided-refactoring",
                "guided-release-the-beast",
                "guided-review",
                "guided-tdd",
                "guided-verify",
            ],
        )

    def test_review_skill_autofixes_only_on_a_writer(self):
        review = read("skills/guided-review/SKILL.md")
        self.assertIn(
            "Auto-fix CRITICAL and HIGH only when the active host can edit.",
            review,
        )
        self.assertIn(
            "The `guided-reviewer` subagent is read-only and does not edit.",
            review,
        )
        self.assertIn("recommend `guided-verify` and stop", review)
        self.assertNotIn("chain to `guided-verify`", review)
        self.assertNotIn("| **Build** |", review)

    def test_refactoring_names_review_and_stops(self):
        text = read("skills/guided-refactoring/SKILL.md")
        self.assertIn("when the human invokes it", text)
        self.assertIn("name `guided-review` and stop", text)
        self.assertIn("refactor: clean, skipped", text)
        self.assertNotIn("always runs", text)
        self.assertNotIn("chain forward", text)
        self.assertNotIn("chain to review", text)

    def test_quality_reference_does_not_coach_typing(self):
        text = read("skills/guided-coding/references/quality-rules.md")
        self.assertNotIn("the human should type", text)

    def test_opencode_test_designer_is_not_named_guided_tdd(self):
        self.assertFalse(
            (ROOT / "agents" / "opencode" / "guided-tdd.md").exists()
        )
        text = read("agents/opencode/guided-test-design.md")
        self.assertIn("name: guided-test-design", text)
        self.assertRegex(text, r"(?m)^mode: subagent$")
        self.assertRegex(text, r"(?m)^  edit: deny$")
        self.assertRegex(text, r"(?m)^  bash: deny$")
        coding = read("agents/opencode/guided-coding.md")
        self.assertIn("guided-test-design: allow", coding)
        self.assertNotIn("guided-tdd:", coding)

    def test_plan_agent_keeps_memory_and_portable_validator(self):
        text = read("agents/opencode/guided-plan.md")
        self.assertIn('"AGENTS.md": allow', text)
        self.assertIn("py -3", text)
        self.assertIn("python3", text)
        self.assertIn("Do not implement", text)

    def test_readme_has_one_host_phase_contract(self):
        text = read("README.md")
        self.assertIn("## Host phase contract", text)
        self.assertIn("does not auto-chain", text)
        self.assertIn("guided-test-design", text)
        self.assertIn(
            "OpenCode loads skills from both `~/.config/opencode/skills` "
            "and `~/.agents/skills`.",
            text,
        )

    def test_installers_remove_the_retired_tdd_agent_name(self):
        ps1 = read("install.ps1")
        sh = read("install.sh")
        self.assertIn("guided-tdd.md", ps1)
        self.assertIn("Remove-Item", ps1)
        self.assertIn(
            'rm -f "$HOME/.config/opencode/agent/guided-tdd.md"', sh
        )


    def test_skill_frontmatter_is_zed_codex_and_dsh_loadable(self):
        """Zed/Codex/dsh load a skill only when the closing --- is its own line.

        A fence glued to the description is not a closing delimiter, so the
        host reports that the skill failed to load. Descriptions must also
        stay inside the Agent Skills 1..1024 character gate (Codex follows
        that spec; older experimental Codex docs used a tighter 500-char
        cap that no longer applies). dsh requires kebab-case name +
        description frontmatter the same way.
        """
        for skill in (
            "guided-buddy",
            "guided-docs",
            "guided-frontend",
            "guided-plan",
            "guided-tdd",
            "guided-coding",
            "guided-refactoring",
            "guided-release-the-beast",
            "guided-review",
            "guided-verify",
            "guided-infra",
        ):
            text = read("skills/%s/SKILL.md" % skill)
            with self.subTest(skill=skill):
                lines = text.splitlines()
                self.assertGreaterEqual(len(lines), 4, skill)
                self.assertEqual(lines[0], "---")
                self.assertEqual(lines[1], "name: %s" % skill)
                self.assertTrue(lines[2].startswith("description: "))
                description = lines[2][len("description: "):]
                self.assertFalse(description.endswith("---"), description)
                self.assertGreaterEqual(len(description), 1)
                self.assertLessEqual(len(description), 1024)
                self.assertLessEqual(len(skill), 64)
                self.assertNotRegex(description, r":\s")
                self.assertEqual(lines[3], "---")
                self.assertIn("Codex", description)
                self.assertIn("DeepSeek Harness", description)
                self.assertIn("dsh", description)

    def test_skills_document_codex_and_dsh_host_wiring(self):
        plan = read("skills/guided-plan/SKILL.md")
        self.assertIn("## Codex support", plan)
        self.assertIn("## DeepSeek Harness (dsh) support", plan)
        self.assertIn("validate-plan", plan)
        self.assertIn("~/.agents/skills/", plan)
        self.assertIn("$guided-plan", plan)
        self.assertIn("/guided-plan", plan)
        readme = read("README.md")
        self.assertIn("**Codex**", readme)
        self.assertIn("./install.sh codex", readme)
        self.assertIn("./install.sh dsh", readme)
        agents = read("agents/codex/AGENTS.md")
        self.assertIn("$guided-coding", agents)
        self.assertIn("workspace-write", agents)
        dsh = read("agents/dsh/AGENTS.md")
        self.assertIn("/guided-coding", dsh)
        self.assertIn("workspace-write", dsh)
        self.assertIn("~/.agents/skills", dsh)

    def test_each_skill_has_exclusive_trigger_and_evals(self):
        exclusive = {
            "guided-buddy": "Learning coach only.",
            "guided-docs": "Does not teach step-by-step",
            "guided-frontend": "Design the UI surface before implementation.",
            "guided-plan": "Does not implement",
            "guided-tdd": "Strict test-first only.",
            "guided-coding": "Ship the change.",
            "guided-refactoring": "Clean structure without new behavior.",
            "guided-release-the-beast": "Session orchestrator only.",
            "guided-review": "Quality and security findings only.",
            "guided-verify": "Close the loop with evidence.",
            "guided-infra": "Not a default loop step.",
        }
        for skill, phrase in exclusive.items():
            text = read("skills/%s/SKILL.md" % skill)
            with self.subTest(skill=skill):
                self.assertIn(phrase, text)
                self.assertIn("## Done gate", text)
                self.assertIn("docs/family-contract.md", text)
                scenarios = read("skills/%s/evals/scenarios.md" % skill)
                self.assertIn("**Required**", scenarios)
                self.assertIn("**Forbidden**", scenarios)


    def test_php_trace_and_plan_gate(self):
        import subprocess
        import json
        repo = ROOT
        fixture = repo / "tests" / "fixtures" / "vanilla-php"
        trace = subprocess.run(
            ["python3", "scripts/guided_run.py", "php-trace", "--repo", str(fixture), "--entry", "login.php"],
            cwd=repo, capture_output=True, text=True)
        self.assertIn("PHP TRACE: PASS", trace.stdout)
        self.assertIn("login.php", trace.stdout)
        self.assertIn("auth.php", trace.stdout)
        plan = repo / "tests" / "fixtures" / "plan-no-call.json"
        plan.write_text(json.dumps({
            "goal": "fix login",
            "blast_radius": {"files": ["login.php"]},
            "steps": [{"file": "login.php", "action": "fix"}],
            "test_strategy": ["php -l"],
            "invariants": [],
            "done_criteria": ["blank page gone"],
            "accuracy": "repro",
        }))
        bad = subprocess.run(
            ["python3", "scripts/validate-plan.py", str(plan)],
            cwd=repo, capture_output=True, text=True)
        self.assertIn("PLAN IR: FAIL", bad.stdout)
        self.assertIn("php_call", bad.stdout)

if __name__ == "__main__":
    unittest.main()
