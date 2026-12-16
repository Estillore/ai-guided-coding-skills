"""Rapid testing lane: three layers, one receipt.

Layer 1 sweeps every endpoint without a browser, layer 2 crawls and clicks in
headless Playwright, layer 3 runs written critical-flow specs. Layers 1-2 prove
nothing is broken; only layer 3 proves correctness.
"""
import json
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "guided_run.py"
sys.path.insert(0, str(ROOT / "scripts"))


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def run_guided(*args, timeout=180):
    return subprocess.run(
        [sys.executable, str(SCRIPT), *map(str, args)],
        cwd=str(ROOT), capture_output=True, encoding="utf-8",
        errors="replace", timeout=timeout)


PAGE = """<!doctype html><html><body>
<h1>Home</h1>
<a href="/about">About</a> <a href="/broken">Broken link</a>
<a href="https://example.com/">External</a>
<button id="hello" onclick="document.getElementById('out').textContent='hi'">Hello</button>
<button id="bad" onclick="console.error('boom from button')">Bad</button>
<button id="del" onclick="fetch('/api/orders/1',{method:'DELETE'})">Delete order</button>
<span id="out"></span>
<a href="/contact">Contact</a>
<form method="post" action="/orders"><input name="name" required minlength="2"><button type="submit">Save</button></form>
</body></html>"""

CONTACT = """<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>@media (max-width: 600px) { .wide { width: 900px; } }</style></head><body>
<nav><a href="/">Home</a></nav>
<form method="post" action="/contact">
<label>Name <input name="name" required minlength="2" maxlength="40"></label>
<label>Email <input name="email" type="email" required></label>
<label>Age <input name="age" type="number" min="18" max="99"></label>
<button type="submit">Send</button></form>
<div class="wide"></div>
</body></html>"""


class App(BaseHTTPRequestHandler):
    broken_about = False
    leak_admin = False
    contacts = []
    accept_bad_contact = False

    def log_message(self, *a):
        pass

    def send(self, code, body="", ctype="text/html", headers=None):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        cookie = self.headers.get("Cookie", "")
        if path == "/":
            return self.send(200, PAGE)
        if path == "/about":
            if App.broken_about:
                return self.send(200, "<p>about</p><script>null.x</script>")
            return self.send(200, "<p>about</p><a href='/'>Home</a>")
        if path == "/broken":
            return self.send(500, "oops")
        if path == "/admin":
            if "session=ok" in cookie or App.leak_admin:
                return self.send(200, "<p>admin</p>")
            return self.send(302, "", headers={"Location": "/login"})
        if path == "/login":
            return self.send(200, "<form method='post' action='/login'>"
                             "<input name='email'><input name='password' type='password'>"
                             "<button type='submit'>Log in</button></form>")
        if path == "/contact":
            flash = "<p class='flash'>Thanks, we got it</p>" if "sent=1" in self.path else ""
            items = "".join("<li>%s</li>" % c for c in App.contacts)
            return self.send(200, CONTACT.replace("</body>", flash + "<ul>" + items + "</ul></body>"))
        if path == "/api/health":
            return self.send(200, '{"ok":true}', "application/json")
        if path == "/api/crash":
            return self.send(500, '{"error":"x"}', "application/json")
        return self.send(404, "missing")

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body_text = self.rfile.read(n).decode("utf-8", "replace")
        if self.path == "/orders":
            return self.send(422, '{"errors":{"name":["required"]}}', "application/json")
        if self.path == "/contact":
            from urllib.parse import parse_qs
            form = {k: v[0] for k, v in parse_qs(body_text).items()}
            name, email = form.get("name", ""), form.get("email", "")
            if App.accept_bad_contact or (len(name) >= 2 and "@" in email):
                App.contacts.append(name or "(empty)")
                return self.send(302, "", headers={"Location": "/contact?sent=1"})
            return self.send(422, "<p class='error'>The name and email fields are invalid.</p>")
        if self.path == "/login":
            return self.send(302, "", headers={"Location": "/admin",
                                               "Set-Cookie": "session=ok"})
        return self.send(404)

    def do_DELETE(self):
        return self.send(204)


ROUTES = [
    {"method": "GET", "path": "/"},
    {"method": "GET", "path": "/about"},
    {"method": "GET", "path": "/admin", "auth": True},
    {"method": "GET", "path": "/login"},
    {"method": "GET", "path": "/api/health"},
    {"method": "POST", "path": "/orders"},
    {"method": "DELETE", "path": "/api/orders/{id}"},
]


class ServerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), App)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        App.broken_about = False
        App.leak_admin = False
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.routes = self.dir / "routes.json"
        self.routes.write_text(json.dumps(ROUTES), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def rapid(self, *extra):
        r = run_guided("rapid", "--base-url", self.base, "--repo", self.dir,
                       "--routes", self.routes, "--receipts", self.dir / "rc",
                       *extra)
        receipt = self.dir / "rc" / "rapid.json"
        data = json.loads(receipt.read_text()) if receipt.exists() else None
        return r, data


class SafetyTest(ServerCase):
    def test_refuses_a_remote_host_without_staging_flag(self):
        r = run_guided("rapid", "--base-url", "https://app.example.com",
                       "--repo", self.dir, "--receipts", self.dir / "rc")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("RAPID: FAIL", r.stdout)
        self.assertIn("--staging", r.stdout)

    def test_refuses_plain_http_staging(self):
        r = run_guided("rapid", "--base-url", "http://staging.example.com",
                       "--staging", "--repo", self.dir)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)

    def test_missing_base_url_fails(self):
        r = run_guided("rapid", "--repo", self.dir)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--base-url", r.stdout)


class Layer1EndpointSweepTest(ServerCase):
    def test_clean_sweep_passes_and_skips_writes_and_params(self):
        r, data = self.rapid("--layers", "1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        l1 = data["layers"]["1"]
        self.assertEqual(l1["status"], "PASS")
        by = {(e["method"], e["path"]): e for e in l1["endpoints"]}
        self.assertEqual(by[("GET", "/admin")]["guest_status"], 302)
        self.assertEqual(by[("POST", "/orders")]["result"], "SKIP")
        self.assertEqual(by[("DELETE", "/api/orders/{id}")]["result"], "SKIP")
        self.assertIn("RAPID: PASS", r.stdout)
        self.assertIn("EVIDENCE:", r.stdout)

    def test_500_fails_the_sweep(self):
        self.routes.write_text(json.dumps(ROUTES + [
            {"method": "GET", "path": "/api/crash"}]), encoding="utf-8")
        r, data = self.rapid("--layers", "1")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(data["layers"]["1"]["status"], "FAIL")
        self.assertTrue(any(f["kind"] == "server_error"
                            for f in data["layers"]["1"]["findings"]))

    def test_protected_route_open_to_guests_fails(self):
        App.leak_admin = True
        r, data = self.rapid("--layers", "1")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertTrue(any(f["kind"] == "missing_auth"
                            for f in data["layers"]["1"]["findings"]))

    def test_writes_probe_validation_only_with_allow_writes(self):
        r, data = self.rapid("--layers", "1", "--allow-writes")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        by = {(e["method"], e["path"]): e for e in data["layers"]["1"]["endpoints"]}
        self.assertEqual(by[("POST", "/orders")]["status"], 422)


class DiscoveryTest(unittest.TestCase):
    def setUp(self):
        import guided_rapid
        self.gr = guided_rapid

    def test_next_app_router_pages_and_handlers(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / "app"
            (app / "products").mkdir(parents=True)
            (app / "(marketing)" / "about").mkdir(parents=True)
            (app / "api" / "products").mkdir(parents=True)
            (app / "orders" / "[id]").mkdir(parents=True)
            (app / "page.tsx").write_text("export default function P(){}")
            (app / "products" / "page.tsx").write_text("")
            (app / "(marketing)" / "about" / "page.tsx").write_text("")
            (app / "orders" / "[id]" / "page.tsx").write_text("")
            (app / "api" / "products" / "route.ts").write_text(
                "export async function GET(){}\nexport async function POST(){}\n")
            (Path(tmp) / "package.json").write_text('{"dependencies":{"next":"15"}}')
            routes, source = self.gr.discover_routes(tmp)
            got = {(r["method"], r["path"]) for r in routes}
            self.assertEqual(source, "next-app-router")
            self.assertIn(("GET", "/"), got)
            self.assertIn(("GET", "/products"), got)
            self.assertIn(("GET", "/about"), got)
            self.assertIn(("GET", "/orders/{id}"), got)
            self.assertIn(("POST", "/api/products"), got)

    def test_laravel_route_files_fallback_marks_auth(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes = Path(tmp) / "routes"
            routes.mkdir()
            (routes / "web.php").write_text(
                "<?php\nRoute::get('/', fn() => 1);\n"
                "Route::middleware(['auth'])->group(function () {\n"
                "    Route::get('/admin', fn() => 1);\n"
                "});\n"
                "Route::post('/orders', fn() => 1);\n")
            (Path(tmp) / "composer.json").write_text('{"require":{"laravel/framework":"^13"}}')
            found, source = self.gr.discover_routes(tmp)
            got = {(r["method"], r["path"]): r for r in found}
            self.assertEqual(source, "laravel-route-files")
            self.assertTrue(got[("GET", "/admin")].get("auth"))
            self.assertFalse(got[("GET", "/")].get("auth"))
            self.assertIn(("POST", "/orders"), got)

    def test_laravel_route_list_json_is_parsed(self):
        rows = [{"method": "GET|HEAD", "uri": "admin", "middleware": ["web", "auth"]},
                {"method": "POST", "uri": "orders/{order}", "middleware": ["web"]}]
        found = self.gr.parse_laravel_route_list(json.dumps(rows))
        got = {(r["method"], r["path"]): r for r in found}
        self.assertTrue(got[("GET", "/admin")]["auth"])
        self.assertIn(("POST", "/orders/{order}"), got)

    def test_go_and_rust_and_python_route_literals(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "routes").mkdir()
            (Path(tmp) / "routes" / "web.go").write_text(
                'r.Get("/orders", h)\nr.Post("/orders", h)\n')
            (Path(tmp) / "go.mod").write_text("module x\n")
            found, source = self.gr.discover_routes(tmp)
            got = {(r["method"], r["path"]) for r in found}
            self.assertIn(("GET", "/orders"), got)
            self.assertIn(("POST", "/orders"), got)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "app").mkdir()
            (Path(tmp) / "app" / "main.py").write_text(
                '@app.get("/items")\ndef items(): ...\n'
                '@app.route("/login", methods=["GET", "POST"])\ndef login(): ...\n')
            (Path(tmp) / "pyproject.toml").write_text("")
            found, source = self.gr.discover_routes(tmp)
            got = {(r["method"], r["path"]) for r in found}
            self.assertIn(("GET", "/items"), got)
            self.assertIn(("POST", "/login"), got)

    def test_destructive_labels_are_recognised(self):
        for label in ("Delete order", "Log out", "Pay now", "Remove", "Reset"):
            self.assertTrue(self.gr.is_destructive(label), label)
        for label in ("Save", "About", "Search", "Next page"):
            self.assertFalse(self.gr.is_destructive(label), label)


def playwright_ready():
    try:
        import guided_rapid
        return guided_rapid.browser_available()[0]
    except ImportError:
        return False


@unittest.skipUnless(playwright_ready(), "Playwright + Chromium not available")
class Layer2BrowserTest(ServerCase):
    def test_crawl_clicks_and_skips_destructive(self):
        r, data = self.rapid("--layers", "2")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        l2 = data["layers"]["2"]
        paths = {p["path"] for p in l2["pages"]}
        self.assertIn("/about", paths)
        self.assertNotIn("https://example.com/", paths)
        kinds = {f["kind"] for f in l2["findings"]}
        self.assertIn("server_error", kinds)
        self.assertIn("console_error", kinds)
        self.assertTrue(any(s["label"].startswith("Delete")
                            for s in l2["skipped_destructive"]))
        shots = [f.get("screenshot") for f in l2["findings"] if f.get("screenshot")]
        self.assertTrue(shots and all(Path(s).exists() for s in shots))

    def test_js_error_on_a_linked_page_is_caught(self):
        App.broken_about = True
        r, data = self.rapid("--layers", "2")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertTrue(any(f["kind"] == "page_error" and f["path"] == "/about"
                            for f in data["layers"]["2"]["findings"]))


class Layer3FlowTest(ServerCase):
    def test_no_flows_is_skip_and_says_correctness_unproven(self):
        r, data = self.rapid("--layers", "1,3")
        self.assertEqual(data["layers"]["3"]["status"], "SKIP")
        self.assertIn("correctness", r.stdout.lower())

    @unittest.skipUnless(playwright_ready(), "Playwright + Chromium not available")
    def test_written_flow_asserts_outcome(self):
        flows = self.dir / "flows.json"
        flows.write_text(json.dumps({"flows": [{
            "name": "login lands on admin",
            "steps": [
                {"goto": "/login"},
                {"fill": "input[name=email]", "value": "tester@example.test"},
                {"click": "button[type=submit]"},
                {"expect_url": "/admin"},
                {"expect_text": "admin"},
            ]}]}), encoding="utf-8")
        r, data = self.rapid("--layers", "3", "--flows", flows)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(data["layers"]["3"]["status"], "PASS")

        flows.write_text(json.dumps({"flows": [{
            "name": "wrong expectation",
            "steps": [{"goto": "/login"}, {"expect_text": "Welcome back"}]}]}),
            encoding="utf-8")
        r, data = self.rapid("--layers", "3", "--flows", flows)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(data["layers"]["3"]["status"], "FAIL")


class FormExerciseTest(ServerCase):
    def setUp(self):
        super().setUp()
        App.contacts = []
        App.accept_bad_contact = False

    def contact_form(self, data, viewport="desktop"):
        forms = data["viewports"][viewport]["forms"]
        hits = [f for f in forms if f["page"] == "/contact"]
        self.assertEqual(len(hits), 1, forms)
        return hits[0]

    @unittest.skipUnless(playwright_ready(), "Playwright + Chromium not available")
    def test_form_valid_empty_and_invalid_submissions(self):
        r, data = self.rapid("--layers", "2", "--allow-writes")
        f = self.contact_form(data)
        self.assertTrue(f["filled"], f)
        self.assertTrue(f["submitted"], f)
        self.assertTrue(f["success_verified"], f)
        self.assertTrue(f["validation_verified"], f)
        self.assertTrue(any(c.startswith("Rapid") or "@" in c for c in App.contacts) or App.contacts, App.contacts)

    @unittest.skipUnless(playwright_ready(), "Playwright + Chromium not available")
    def test_form_that_accepts_invalid_input_fails_validation_check(self):
        App.accept_bad_contact = True
        r, data = self.rapid("--layers", "2", "--allow-writes")
        f = self.contact_form(data)
        self.assertFalse(f["validation_verified"], f)
        self.assertEqual(r.returncode, 1, r.stdout)

    @unittest.skipUnless(playwright_ready(), "Playwright + Chromium not available")
    def test_forms_are_not_submitted_without_allow_writes(self):
        r, data = self.rapid("--layers", "2")
        f = self.contact_form(data)
        self.assertFalse(f["submitted"], f)
        self.assertIn("allow-writes", f["reason"])
        self.assertEqual(App.contacts, [])


class FeatureInventoryTest(ServerCase):
    @unittest.skipUnless(playwright_ready(), "Playwright + Chromium not available")
    def test_every_feature_is_listed_with_coverage(self):
        r, data = self.rapid("--layers", "1,2")
        inv = data["features"]
        names = {f["feature"] for f in inv}
        self.assertIn("contact", names)
        self.assertIn("about", names)
        for f in inv:
            self.assertIn(f["coverage"], ("tested", "skipped"), f)
            if f["coverage"] == "skipped":
                self.assertTrue(f.get("reason"), f)
        self.assertIn("feature", r.stdout.lower())


class ViewportTest(ServerCase):
    @unittest.skipUnless(playwright_ready(), "Playwright + Chromium not available")
    def test_responsive_app_runs_desktop_and_mobile_and_flags_overflow(self):
        r, data = self.rapid("--layers", "2")
        self.assertTrue(data["responsive"]["responsive"], data["responsive"])
        self.assertIn("desktop", data["viewports"])
        mobile = [v for v in data["viewports"] if v != "desktop"]
        self.assertTrue(mobile, data["viewports"].keys())
        for v in mobile:
            self.assertTrue(any(f["kind"] == "horizontal_overflow"
                                for f in data["viewports"][v]["findings"]), v)


class SkillTextTest(unittest.TestCase):
    def test_verify_owns_the_rapid_lane_with_three_layers(self):
        text = read("skills/guided-verify/SKILL.md")
        self.assertIn("Rapid test lane", text)
        self.assertIn("references/rapid-testing.md", text)
        self.assertIn("guided_run.py rapid", text)
        ref = read("skills/guided-verify/references/rapid-testing.md")
        for phrase in ("Layer 1", "Layer 2", "Layer 3",
                       "only Layer 3 proves correctness",
                       "never production", "playwright.dev",
                       "Codex", "DeepSeek Harness", "network_access"):
            self.assertIn(phrase, ref, phrase)

    def test_coding_and_review_point_at_the_lane_without_auto_chain(self):
        self.assertIn("rapid", read("skills/guided-coding/SKILL.md"))
        self.assertIn("rapid", read("skills/guided-review/SKILL.md"))

    def test_rapid_is_not_a_new_skill(self):
        self.assertFalse((ROOT / "skills" / "guided-rapid").exists())

    def test_evals_cover_rapid_testing(self):
        self.assertIn("GV-03", read("skills/guided-verify/evals/scenarios.md"))

    def test_rapid_hosts_include_codex_and_dsh(self):
        ref = read("skills/guided-verify/references/rapid-testing.md")
        self.assertIn(
            "OpenCode, Kiro, Grok, Zed, Codex, and DeepSeek Harness (dsh) "
            "behave the same",
            ref,
        )
        self.assertIn("Codex sandbox notes", ref)
        self.assertIn("DeepSeek Harness (dsh) sandbox notes", ref)
        self.assertIn("sandbox_workspace_write", ref)


class RoutesFileTest(unittest.TestCase):
    def setUp(self):
        import guided_rapid
        self.gr = guided_rapid

    def routes_file(self, tmp, text):
        f = Path(tmp) / "routes.json"
        f.write_text(text)
        return str(f)

    def test_plain_path_strings_become_get_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes, source = self.gr.discover_routes(
                tmp, self.routes_file(tmp, '["/", "/about"]'))
            self.assertEqual(source, "routes-file")
            self.assertEqual([(r["method"], r["path"]) for r in routes],
                             [("GET", "/"), ("GET", "/about")])

    def test_route_objects_still_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes, _ = self.gr.discover_routes(tmp, self.routes_file(
                tmp, '{"routes": [{"method": "post", "path": "/orders", "auth": true}]}'))
            self.assertEqual([(r["method"], r["path"], r["auth"]) for r in routes],
                             [("POST", "/orders", True)])

    def test_mixed_strings_and_objects_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes, _ = self.gr.discover_routes(tmp, self.routes_file(
                tmp, '["/", {"method": "GET", "path": "/about"}]'))
            self.assertEqual([r["path"] for r in routes], ["/", "/about"])

    def test_invalid_routes_file_fails_without_traceback(self):
        for text in ('[1, "/a"]', '{"path": "/"}', '[{"method": "GET"}]',
                     '"/"', 'not json'):
            with self.subTest(text=text), tempfile.TemporaryDirectory() as tmp:
                p = run_guided("rapid", "--base-url", "http://127.0.0.1:9",
                               "--layers", "1", "--repo", tmp,
                               "--routes", self.routes_file(tmp, text))
                out = p.stdout + p.stderr
                self.assertEqual(p.returncode, 1, out)
                self.assertIn("RAPID: FAIL invalid routes file", out)
                self.assertNotIn("Traceback", out)

    def test_routes_doc_mentions_both_shapes(self):
        ref = read("skills/guided-verify/references/rapid-testing.md")
        row = next(l for l in ref.splitlines() if l.startswith("| `--routes FILE`"))
        self.assertIn("path strings", row)


class HelpTest(unittest.TestCase):
    def test_help_prints_usage_and_exits_zero(self):
        for flag in ("--help", "-h"):
            with self.subTest(flag=flag):
                p = run_guided("rapid", flag)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn("Usage", p.stdout)
                self.assertIn("--base-url", p.stdout)
                self.assertNotIn("RAPID: FAIL", p.stdout)


if __name__ == "__main__":
    unittest.main()
