"""guided-infra covers managed PaaS starts, cost, CI/CD, alerting, security, and SSO.

The skill text is the contract a host loads, so these checks read the skill,
its ladder reference, and its evals. The harness check runs `growth` and reads
the receipt it writes.
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INFRA = ROOT / "skills" / "guided-infra"
SKILL = INFRA / "SKILL.md"
LADDERS = INFRA / "references" / "evolution-ladders.md"
EVALS = INFRA / "evals" / "scenarios.md"


def read(path):
    return path.read_text(encoding="utf-8")


def both():
    return read(SKILL) + "\n" + read(LADDERS)


class GuidedInfraPaasLadderTest(unittest.TestCase):
    def test_paas_is_a_valid_starting_point(self):
        text = both()
        self.assertRegex(text, r"(?i)managed PaaS.*(starting point|start)")
        for platform in ("Railway", "Fly", "Render", "Cloud Run"):
            self.assertIn(platform, text, platform)
        ladders = read(LADDERS).lower()
        for phrase in ("private networking", "only the web service", "healthcheck",
                       "replicas", "serverless", "volume", "backup"):
            self.assertIn(phrase, ladders, phrase)
        self.assertRegex(ladders, r"railway\.internal")

    def test_railway_docs_are_cited_from_current_urls(self):
        text = both()
        for url in (
            "https://docs.railway.com/networking/private-networking",
            "https://docs.railway.com/deployments/healthchecks",
            "https://docs.railway.com/pricing/cost-control",
            "https://docs.railway.com/volumes/backups",
        ):
            self.assertIn(url, text, url)
        self.assertNotIn("docs.railway.com/guides/", text)

    def test_cost_watch_recommends_and_never_applies(self):
        ladders = read(LADDERS).lower()
        for phrase in ("cost watch", "idle", "usage limit", "resource cap"):
            self.assertIn(phrase, ladders, phrase)
        self.assertRegex(ladders, r"recommend\w* freez\w*")
        self.assertRegex(ladders, r"never (freeze|apply|change)")

    def test_ci_cd_and_deploy_safety_rung(self):
        ladders = read(LADDERS).lower()
        for phrase in ("ci/cd", "every push", "staging", "rollback",
                       "snapshot before"):
            self.assertIn(phrase, ladders, phrase)

    def test_alerting_goes_beyond_logs(self):
        ladders = read(LADDERS).lower()
        for phrase in ("uptime monitor", "notify"):
            self.assertIn(phrase, ladders, phrase)

    def test_security_basics(self):
        ladders = read(LADDERS).lower()
        for phrase in ("app-layer rate limit", "image scan",
                       "least-privilege", "sealed"):
            self.assertIn(phrase, ladders, phrase)

    def test_sso_rung_with_single_app_guard(self):
        ladders = read(LADDERS)
        low = ladders.lower()
        self.assertIn("second app", low)
        self.assertRegex(ladders, r"OAuth2/OIDC")
        self.assertIn("Laravel Passport", ladders)
        self.assertIn("custom domain", low)
        self.assertIn("company portal", low)
        self.assertRegex(low, r"shared[- ]cookie")
        self.assertRegex(low, r"coupling")
        self.assertRegex(low, r"do not build sso for a single app")

    def test_rung_skip_guard_stays(self):
        text = both()
        self.assertIn("Don't skip rungs.", text)
        self.assertRegex(text, r"(?i)no kubernetes for a (small|tiny|2-service)")

    def test_skill_stays_compact_and_keeps_the_contract(self):
        skill = read(SKILL)
        self.assertLessEqual(len(skill.splitlines()), 190)
        self.assertIn("references/evolution-ladders.md", skill)
        self.assertIn("Recommend, never apply", skill)
        self.assertIn("## Done gate", skill)
        self.assertNotIn("## Quality Layer", skill)
        self.assertNotIn("the human should type", skill)

    def test_no_narration_comments_in_examples(self):
        for path in (SKILL, LADDERS, EVALS):
            inside = False
            for line in read(path).splitlines():
                if line.startswith("\`\`\`"):
                    inside = not inside
                    continue
                if not inside:
                    continue
                s = line.strip()
                if s.startswith("#"):
                    self.assertRegex(s, r"^#{1,6} ", "%s: %s" % (path.name, s))
                    continue
                self.assertFalse(s.startswith(("//", "/*", "-- ", "{/*")),
                                 "%s: %s" % (path.name, s))

    def test_evals_cover_the_new_rungs(self):
        evals = read(EVALS)
        ids = re.findall(r"(?m)^### (GI-\d+)", evals)
        self.assertGreaterEqual(len(ids), 6, ids)
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(evals.count("**Required**"), len(ids))
        self.assertEqual(evals.count("**Forbidden**"), len(ids))
        low = evals.lower()
        for phrase in ("railway", "idle", "staging", "second app", "kubernetes"):
            self.assertIn(phrase, low, phrase)

    def test_changelog_records_the_change(self):
        log = read(INFRA / "CHANGELOG.md")
        self.assertIn("PaaS", log)
        self.assertIn("SSO", log)


class GrowthDetectsPaasTest(unittest.TestCase):
    def growth_facts(self, repo):
        r = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "guided_run.py"),
             "growth", "--repo", str(repo), "--no-memory"],
            capture_output=True, encoding="utf-8", timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        receipts = sorted(Path(repo).glob("guided-receipts/*/growth.json"))
        self.assertTrue(receipts, "no growth receipt")
        return r.stdout, json.loads(receipts[-1].read_text())["facts"]

    def test_railway_config_is_reported_as_paas(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "railway.json").write_text("{}")
            Path(tmp, "nixpacks.toml").write_text("")
            out, facts = self.growth_facts(tmp)
            self.assertEqual(facts["paas"], ["nixpacks.toml", "railway.json"])
            self.assertRegex(out, r"paas=(nixpacks\.toml,railway\.json|railway\.json,nixpacks\.toml)")

    def test_no_paas_config_reports_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, facts = self.growth_facts(tmp)
            self.assertEqual(facts["paas"], [])
            self.assertIn("paas=none", out)


if __name__ == "__main__":
    unittest.main()
