"""Codex and DeepSeek Harness (dsh) must stay at host parity with the others.

Fails when a doc/skill lists supported hosts without Codex or dsh, or when
another host has a dedicated config surface that either lacks.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

HOSTS = ("Kiro", "Grok", "OpenCode", "Zed", "Codex", "DeepSeek Harness")
# Sentence openers that introduce a multi-host list.
HOST_LIST_OPEN = re.compile(
    r"(?:Works in|Works with|behave the same)\b[^\n.]{0,260}",
    re.IGNORECASE,
)
# Explicit host lists that predate Codex or dsh.
LEGACY_WITHOUT_CODEX = (
    "OpenCode, Kiro, Grok, and Zed behave",
    "Kiro, Grok, OpenCode, and Zed.",
    "Kiro, Grok, OpenCode, and Zed ",
)
LEGACY_WITHOUT_DSH = (
    "OpenCode, Kiro, Grok, Zed, and Codex behave the same",
    "Works in Kiro, Grok, OpenCode, Zed, and Codex.",
)


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def skill_dirs():
    return sorted(
        p for p in (ROOT / "skills").iterdir()
        if p.is_dir() and not p.name.startswith((".", "_"))
        and (p / "SKILL.md").is_file()
    )


class HostListParityTest(unittest.TestCase):
    def test_every_skill_description_names_codex_and_dsh(self):
        for skill in skill_dirs():
            text = read("skills/%s/SKILL.md" % skill.name)
            line = text.splitlines()[2]
            with self.subTest(skill=skill.name):
                self.assertTrue(line.startswith("description: "))
                self.assertIn("Codex", line)
                self.assertIn("DeepSeek Harness", line)
                self.assertIn("dsh", line)

    def test_no_legacy_host_list_without_codex_or_dsh(self):
        roots = [
            ROOT / "skills",
            ROOT / "docs",
            ROOT / "README.md",
            ROOT / "AGENTS.md",
            ROOT / "mcp",
            ROOT / "agents" / "codex",
            ROOT / "agents" / "dsh",
        ]
        files = []
        for root in roots:
            if root.is_file():
                files.append(root)
            else:
                files.extend(root.rglob("*.md"))
                files.extend(root.rglob("*.toml"))
                files.extend(root.rglob("*.yml"))
                files.extend(root.rglob("*.yaml"))
                files.extend(root.rglob("*.jsonc"))
        for path in files:
            if "backup-old" in path.parts:
                continue
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(ROOT).as_posix()
            with self.subTest(path=rel):
                for phrase in LEGACY_WITHOUT_CODEX + LEGACY_WITHOUT_DSH:
                    self.assertNotIn(phrase, text, phrase)
                for match in HOST_LIST_OPEN.finditer(text):
                    snippet = match.group(0)
                    named = [h for h in ("Kiro", "Grok", "OpenCode", "Zed")
                             if h in snippet]
                    if len(named) >= 2:
                        self.assertIn(
                            "Codex", snippet,
                            "host list omits Codex: %r in %s" % (snippet, rel),
                        )
                        self.assertTrue(
                            "DeepSeek Harness" in snippet or "dsh" in snippet,
                            "host list omits dsh: %r in %s" % (snippet, rel),
                        )


class CodexConfigParityTest(unittest.TestCase):
    def test_installer_targets_include_codex(self):
        for script in ("install.sh", "install.ps1"):
            text = read(script)
            with self.subTest(script=script):
                self.assertIn("codex", text.lower())
                self.assertIn("agents/codex/AGENTS.md",
                              text.replace("\\", "/"))

    def test_mcp_snippet_exists_for_every_host_including_codex(self):
        expected = {
            "opencode": "mcp/opencode.jsonc",
            "kiro": "mcp/kiro-mcp.json",
            "grok": "mcp/grok-mcp.json",
            "zed": "mcp/zed-settings.jsonc",
            "codex": "mcp/codex-config.toml",
            "dsh": "mcp/dsh-cordis.patch.yml",
        }
        for host, rel in expected.items():
            with self.subTest(host=host):
                self.assertTrue((ROOT / rel).is_file(), rel)
        readme = read("mcp/README.md")
        self.assertIn("codex", readme.lower())
        self.assertIn("dsh", readme.lower())
        self.assertIn("playwright", readme.lower())

    def test_codex_mcp_has_php_servers_plus_optional_playwright(self):
        text = read("mcp/codex-config.toml")
        for name in ("phpstan", "phpcs", "php-composer", "laravel-boost",
                     "playwright"):
            self.assertIn("[mcp_servers.%s]" % name, text)
        self.assertIn('args = ["@playwright/mcp@latest"]', text)
        self.assertIn("enabled = false", text)

    def test_codex_routing_agent_file_exists(self):
        text = read("agents/codex/AGENTS.md")
        for phrase in ("$guided-coding", "workspace-write",
                       "network_access", "validate-plan", "SKIP"):
            self.assertIn(phrase, text, phrase)

    def test_opencode_and_zed_host_extras_have_codex_counterpart(self):
        self.assertTrue((ROOT / "agents" / "opencode").is_dir())
        self.assertTrue((ROOT / "agents" / "zed" / "profiles.snippet.jsonc")
                        .is_file())
        self.assertTrue((ROOT / "agents" / "codex" / "AGENTS.md").is_file())


class DshConfigParityTest(unittest.TestCase):
    def test_installer_targets_include_dsh(self):
        for script in ("install.sh", "install.ps1"):
            text = read(script)
            with self.subTest(script=script):
                self.assertIn("dsh", text.lower())
                self.assertIn("agents/dsh/AGENTS.md",
                              text.replace("\\", "/"))
                self.assertIn(".agents/skills", text.replace("\\", "/"))
                # Prefer shared root; warn against duplicate ~/.dsh/skills.
                self.assertIn("do not also install under", text.lower())

    def test_dsh_mcp_has_php_servers_plus_optional_playwright(self):
        text = read("mcp/dsh-cordis.patch.yml")
        for name in ("phpstan", "phpcs", "php-composer", "laravel-boost",
                     "playwright"):
            self.assertIn("serverName: %s" % name, text)
        self.assertIn("@deepseek-ai/dsh-mcp-client", text)
        self.assertIn("disabled: true", text)
        self.assertIn("@playwright/mcp@latest", text)

    def test_dsh_routing_agent_file_exists(self):
        text = read("agents/dsh/AGENTS.md")
        for phrase in ("/guided-coding", "workspace-write",
                       "validate-plan", "SKIP", "~/.agents/skills",
                       "~/.dsh/skills", "rank"):
            self.assertIn(phrase, text, phrase)

    def test_opencode_and_zed_host_extras_have_dsh_counterpart(self):
        self.assertTrue((ROOT / "agents" / "opencode").is_dir())
        self.assertTrue((ROOT / "agents" / "zed" / "profiles.snippet.jsonc")
                        .is_file())
        self.assertTrue((ROOT / "agents" / "dsh" / "AGENTS.md").is_file())


class RapidTestingHostParityTest(unittest.TestCase):
    def test_rapid_docs_list_codex_dsh_and_sandbox_notes(self):
        ref = read("skills/guided-verify/references/rapid-testing.md")
        self.assertIn("Codex", ref)
        self.assertIn("DeepSeek Harness", ref)
        self.assertIn("sandbox_workspace_write", ref)
        self.assertIn("network_access", ref)
        self.assertIn("filesystem", ref.lower())
        self.assertIn("never PASS", ref)
        self.assertNotIn("OpenCode, Kiro, Grok, and Zed behave the same", ref)
        self.assertNotIn(
            "OpenCode, Kiro, Grok, Zed, and Codex behave the same", ref
        )
        self.assertIn(
            "OpenCode, Kiro, Grok, Zed, Codex, and DeepSeek Harness (dsh) "
            "behave the same",
            ref,
        )

    def test_verify_skill_codex_and_dsh_sections_cover_rapid(self):
        text = read("skills/guided-verify/SKILL.md")
        self.assertIn("## Codex support", text)
        self.assertIn("## DeepSeek Harness (dsh) support", text)
        self.assertIn("network_access", text)
        self.assertIn("rapid-testing.md", text)


class GuidedRunSnippetTest(unittest.TestCase):
    def test_print_snippet_codex_includes_playwright(self):
        import subprocess
        import sys
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "guided_run.py"),
             "mcp", "--print-snippet", "codex"],
            cwd=str(ROOT), capture_output=True, encoding="utf-8",
            errors="replace", timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("[mcp_servers.playwright]", r.stdout)
        self.assertIn("@playwright/mcp@latest", r.stdout)

    def test_print_snippet_dsh_includes_playwright(self):
        import subprocess
        import sys
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "guided_run.py"),
             "mcp", "--print-snippet", "dsh"],
            cwd=str(ROOT), capture_output=True, encoding="utf-8",
            errors="replace", timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("mcp-playwright", r.stdout)
        self.assertIn("@deepseek-ai/dsh-mcp-client", r.stdout)
        self.assertIn("@playwright/mcp@latest", r.stdout)
        self.assertIn("disabled: true", r.stdout)


if __name__ == "__main__":
    unittest.main()
