"""Mobile support contract: stack detection + lane in guided_run.py, and the
skill text that points Flutter, Ionic, React Native/Expo, SwiftUI, Compose
and Kotlin Multiplatform projects at their rules and docs."""
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "guided_run.py"

_spec = importlib.util.spec_from_file_location("guided_run_mobile", SCRIPT)
gr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gr)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def make_repo(files):
    d = tempfile.mkdtemp(prefix="mobile-")
    for rel, body in files.items():
        p = Path(d) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return d


def pkg(**deps):
    return json.dumps({"name": "app", "dependencies": deps})


def stacks(repo):
    return [s["stack"] for s in gr.detect_mobile(repo)]


class DetectMobileTest(unittest.TestCase):
    def test_plain_web_project_is_not_mobile(self):
        self.assertEqual(stacks(make_repo({"package.json": pkg(react="18")})), [])

    def test_expo_from_dependency_and_app_json(self):
        repo = make_repo({"package.json": pkg(expo="~54", react="19",
                                              **{"react-native": "0.81",
                                                 "expo-router": "~6"}),
                          "app.json": json.dumps({"expo": {"name": "x"}})})
        found = gr.detect_mobile(repo)
        self.assertEqual([s["stack"] for s in found], ["expo"])
        self.assertIn("expo-router", found[0]["notes"])

    def test_expo_from_app_config_ts_without_dep(self):
        repo = make_repo({"app.config.ts": "export default { expo: {} };",
                          "package.json": pkg(**{"react-native": "0.81"})})
        self.assertEqual(stacks(repo), ["expo"])

    def test_bare_react_native(self):
        repo = make_repo({"package.json": pkg(**{"react-native": "0.81"}),
                          "metro.config.js": "module.exports = {};"})
        self.assertEqual(stacks(repo), ["react-native"])

    def test_flutter(self):
        repo = make_repo({"pubspec.yaml": "name: app\ndependencies:\n"
                          "  flutter:\n    sdk: flutter\n",
                          "lib/main.dart": "void main() {}"})
        self.assertEqual(stacks(repo), ["flutter"])

    def test_dart_without_flutter_is_not_flutter(self):
        repo = make_repo({"pubspec.yaml": "name: cli\n"})
        self.assertEqual(stacks(repo), [])

    def test_ionic_variants(self):
        for dep, variant in (("@ionic/angular", "angular"),
                             ("@ionic/react", "react"),
                             ("@ionic/vue", "vue")):
            with self.subTest(dep=dep):
                repo = make_repo({"package.json": pkg(**{dep: "^8"}),
                                  "ionic.config.json": "{}"})
                found = gr.detect_mobile(repo)
                self.assertEqual(found[0]["stack"], "ionic")
                self.assertEqual(found[0]["variant"], variant)

    def test_capacitor_alone_is_not_ionic(self):
        repo = make_repo({"package.json": pkg(**{"@capacitor/core": "^7"}),
                          "capacitor.config.ts": "export default {};"})
        self.assertNotIn("ionic", stacks(repo))

    def test_swiftui_xcode_project(self):
        repo = make_repo({"App.xcodeproj/project.pbxproj": "// !$*UTF8*$!",
                          "App/ContentView.swift": "import SwiftUI\n"})
        self.assertEqual(stacks(repo), ["swiftui"])

    def test_swiftui_package(self):
        repo = make_repo({"Package.swift": "// swift-tools-version: 6.0",
                          "Sources/UI/View.swift": "import SwiftUI\n"})
        self.assertEqual(stacks(repo), ["swiftui"])

    def test_jetpack_compose(self):
        repo = make_repo({"settings.gradle.kts": "",
                          "app/build.gradle.kts":
                          'implementation("androidx.compose.ui:ui")'})
        self.assertEqual(stacks(repo), ["compose"])

    def test_compose_multiplatform_is_kmp_not_compose(self):
        repo = make_repo({
            "settings.gradle.kts": "",
            "build.gradle.kts": 'plugins { kotlin("multiplatform") }\n'
                                'implementation(compose.runtime)'})
        self.assertEqual(stacks(repo), ["kmp"])

    def test_priority_order_expo_native_flutter_ionic(self):
        order = gr.MOBILE_PRIORITY
        self.assertLess(order.index("expo"), order.index("flutter"))
        self.assertLess(order.index("swiftui"), order.index("flutter"))
        self.assertLess(order.index("compose"), order.index("flutter"))
        self.assertLess(order.index("flutter"), order.index("ionic"))
        self.assertLess(order.index("ionic"), order.index("kmp"))


def run_lane(repo, tools=(), fake_sh=None):
    """Run cmd_mobile with only the named tools visible to shutil.which."""
    rec = tempfile.mkdtemp(prefix="mobile-rec-")
    buf = io.StringIO()
    patches = [mock.patch.object(
        gr.shutil, "which",
        lambda name: ("/usr/bin/" + name) if name in tools else None)]
    if fake_sh is not None:
        patches.append(mock.patch.object(gr, "sh", fake_sh))
    for p in patches:
        p.start()
    try:
        with redirect_stdout(buf):
            rc = gr.cmd_mobile(["--repo", repo, "--receipts", rec])
    finally:
        for p in patches:
            p.stop()
    receipt = json.loads((Path(rec) / "mobile.json").read_text())
    return rc, buf.getvalue(), receipt


class MobileLaneTest(unittest.TestCase):
    def test_non_mobile_repo_skips(self):
        rc, out, receipt = run_lane(make_repo({"package.json": pkg()}))
        self.assertEqual(rc, 0)
        self.assertEqual(receipt["status"], "SKIP")
        self.assertIn("MOBILE: SKIP", out)

    def test_flutter_without_toolchain_skips_never_passes(self):
        repo = make_repo({"pubspec.yaml": "  flutter:\n    sdk: flutter\n"})
        rc, out, receipt = run_lane(repo, tools=())
        self.assertEqual(rc, 0)
        self.assertEqual(receipt["status"], "SKIP")
        self.assertTrue(receipt["steps"])
        self.assertTrue(all(s["status"] == "SKIP" for s in receipt["steps"]))
        self.assertIn("flutter", out)

    def test_flutter_runs_analyze_and_test(self):
        repo = make_repo({"pubspec.yaml": "  flutter:\n    sdk: flutter\n"})
        calls = []

        def fake_sh(cmd, cwd, timeout=600):
            calls.append(cmd)
            return 0, "ok"
        rc, out, receipt = run_lane(repo, tools=("flutter", "dart"),
                                    fake_sh=fake_sh)
        self.assertEqual(rc, 0)
        self.assertEqual(receipt["status"], "PASS")
        self.assertIn(["flutter", "analyze"], calls)
        self.assertIn(["flutter", "test"], calls)

    def test_failing_check_fails_lane(self):
        repo = make_repo({"pubspec.yaml": "  flutter:\n    sdk: flutter\n"})
        rc, out, receipt = run_lane(repo, tools=("flutter", "dart"),
                                    fake_sh=lambda *a, **k: (1, "error"))
        self.assertEqual(rc, 1)
        self.assertEqual(receipt["status"], "FAIL")

    def test_swiftui_without_xcodebuild_skips(self):
        repo = make_repo({"App.xcodeproj/project.pbxproj": "",
                          "App/V.swift": "import SwiftUI"})
        rc, out, receipt = run_lane(repo, tools=())
        self.assertEqual(rc, 0)
        self.assertEqual(receipt["status"], "SKIP")
        self.assertIn("xcodebuild", json.dumps(receipt))

    def test_ionic_uses_project_scripts(self):
        repo = make_repo({"package.json": json.dumps(
            {"dependencies": {"@ionic/react": "^8"},
             "scripts": {"lint": "eslint .", "test.unit": "vitest",
                         "build": "vite build"}}),
            "ionic.config.json": "{}", "node_modules/.keep": ""})
        calls = []

        def fake_sh(c, *a, **k):
            calls.append(c)
            return 0, ""
        rc, out, receipt = run_lane(repo, tools=("npm", "node"),
                                    fake_sh=fake_sh)
        self.assertEqual(receipt["status"], "PASS")
        self.assertIn(["npm", "run", "lint"], calls)
        self.assertIn(["npm", "run", "test.unit"], calls)

    def test_npm_scripts_without_node_modules_skip(self):
        repo = make_repo({"package.json": json.dumps(
            {"dependencies": {"expo": "^54"},
             "scripts": {"lint": "eslint ."}})})
        rc, out, receipt = run_lane(repo, tools=("npm", "node"))
        self.assertEqual(rc, 0)
        self.assertEqual(receipt["status"], "SKIP")
        self.assertIn("node_modules", json.dumps(receipt))

    def test_cli_dispatches_mobile(self):
        repo = make_repo({"package.json": pkg()})
        rec = tempfile.mkdtemp(prefix="mobile-cli-")
        r = subprocess.run([sys.executable, str(SCRIPT), "mobile", "--repo",
                            repo, "--receipts", rec],
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        self.assertIn("MOBILE: SKIP", r.stdout)


class MobileDocsTest(unittest.TestCase):
    def test_quality_rules_have_mobile_sections(self):
        text = read("skills/guided-coding/references/quality-rules.md")
        for heading in ("## React Native / Expo", "## SwiftUI (iOS)",
                        "## Jetpack Compose (Android)", "## Flutter",
                        "## Ionic", "Kotlin Multiplatform"):
            with self.subTest(heading=heading):
                self.assertIn(heading, text)
        self.assertIn("references/mobile.md", text)

    def test_quality_rules_list_official_docs(self):
        text = read("skills/guided-coding/references/quality-rules.md")
        for url in ("https://docs.expo.dev/", "https://reactnative.dev/",
                    "https://developer.apple.com/documentation/swiftui",
                    "https://developer.android.com/develop/ui/compose",
                    "https://docs.flutter.dev/",
                    "https://ionicframework.com/docs",
                    "https://capacitorjs.com/docs",
                    "https://kotlinlang.org/docs/multiplatform.html"):
            with self.subTest(url=url):
                self.assertIn(url, text)

    def test_mobile_reference_covers_testing_and_release(self):
        text = read("skills/guided-coding/references/mobile.md")
        for word in ("Maestro", "integration_test", "XCUITest",
                     "Compose UI", "Playwright", "Appium", "Detox",
                     "EAS", "signing", "permissions", "safe area",
                     "offline", "back", "orientation", "SKIP"):
            with self.subTest(word=word):
                self.assertIn(word, text)

    def test_skills_point_at_mobile_reference(self):
        for skill in ("guided-coding", "guided-verify", "guided-review",
                      "guided-plan", "guided-tdd", "guided-frontend",
                      "guided-buddy"):
            with self.subTest(skill=skill):
                text = read("skills/%s/SKILL.md" % skill)
                self.assertIn("mobile.md", text)

    def test_frontend_classifies_mobile_surface(self):
        text = read("skills/guided-frontend/SKILL.md")
        self.assertIn("**mobile**", text)

    def test_evals_cover_each_full_depth_stack(self):
        blob = "".join(p.read_text(encoding="utf-8")
                       for p in (ROOT / "skills").rglob("evals/scenarios.md"))
        for word in ("Expo", "SwiftUI", "Compose", "Flutter", "Ionic"):
            with self.subTest(word=word):
                self.assertIn(word, blob)

    def test_comment_policy_still_applies(self):
        text = read("skills/guided-coding/references/quality-rules.md")
        self.assertIn("## Comments (language-agnostic)", text)


if __name__ == "__main__":
    unittest.main()
