#!/usr/bin/env python3
"""guided-rapid: rapid testing lane for guided-verify (three layers).

Layer 1  endpoint sweep without a browser: every route, status, guest access
         on auth routes, write validation with --allow-writes, 500s, slow.
Layer 2  headless Playwright crawl + click-through + full form exercise, per
         viewport (desktop, plus iPhone/Pixel emulation when responsive).
Layer 3  written critical-flow specs (docs/rapid-flows.json) that assert
         outcomes.

Layers 1-2 prove nothing is broken. Only layer 3 proves correctness.

Usage (via the harness):
    python guided_run.py rapid --base-url http://127.0.0.1:8000 [--repo DIR]
        [--layers 1,2,3] [--routes FILE] [--flows FILE] [--staging]
        [--allow-writes] [--viewports auto|desktop|all] [--storage-state FILE]
        [--slow-ms N] [--max-pages N] [--receipts DIR]

Stdlib only, plus the optional external playwright package for layers 2-3.
Local by default; a remote host needs --staging over https and must never be
production. Exit 0 PASS or SKIP, 1 FAIL.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
DESTRUCTIVE = re.compile(
    r"\b(delete|remove|destroy|log ?out|sign ?out|pay|payment|purchase|"
    r"checkout|reset|drop|wipe|unsubscribe|deactivate|cancel|archive|"
    r"refund|revoke|discard|clear)\b", re.I)
SUCCESS_TEXT = re.compile(
    r"\b(success|successfully|saved|created|updated|thank(s| you)|sent|"
    r"submitted|added|welcome)\b", re.I)
ERROR_SELECTORS = (".error", ".errors", ".invalid-feedback", ".text-red-500",
                   ".text-red-600", ".text-danger", "[role=alert]",
                   "[aria-invalid=true]", ".is-invalid")
RESPONSIVE_SEEN = {}
MOBILE_DEVICES = ("iPhone 13", "Pixel 5")
IGNORE_DIRS = {"node_modules", "vendor", ".git", "storage", "guided-receipts",
               ".next", "dist", "build", "__pycache__", "venv", ".venv"}


def is_destructive(label):
    return bool(DESTRUCTIVE.search(label or ""))


def _read(path, limit=1_000_000):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    except OSError:
        return ""


def _walk(root, exts, cap=4000):
    out = []
    if not os.path.isdir(root):
        return out
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]
        for name in files:
            if name.endswith(exts):
                out.append(os.path.join(base, name))
                if len(out) >= cap:
                    return out
    return out


def _norm(path):
    path = "/" + (path or "").strip().lstrip("/")
    return path if path == "/" else path.rstrip("/")


def _route(method, path, auth=False, source=None):
    r = {"method": method.upper(), "path": _norm(path), "auth": bool(auth)}
    if source:
        r["source"] = source
    return r


def _dedupe(routes):
    seen, out = set(), []
    for r in routes:
        key = (r["method"], r["path"])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def parse_laravel_route_list(text):
    try:
        rows = json.loads(text[text.index("["):])
    except (ValueError, TypeError):
        return []
    out = []
    for row in rows if isinstance(rows, list) else []:
        mw = row.get("middleware") or []
        if isinstance(mw, str):
            mw = re.split(r"[,\s]+", mw)
        auth = any(str(m) == "auth" or str(m).startswith("auth:")
                   for m in mw)
        for m in str(row.get("method", "GET")).split("|"):
            if m and m != "HEAD":
                out.append(_route(m, row.get("uri", "/"), auth,
                                  "laravel-route-list"))
    return _dedupe(out)


def _laravel_artisan(repo):
    if not os.path.isfile(os.path.join(repo, "artisan")):
        return []
    import subprocess
    try:
        p = subprocess.run(["php", "artisan", "route:list", "--json"],
                           cwd=repo, capture_output=True, text=True,
                           timeout=90)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return parse_laravel_route_list(p.stdout) if p.returncode == 0 else []


LARAVEL_CALL = re.compile(
    r"Route::(get|post|put|patch|delete|any|view|resource|apiResource)"
    r"\(\s*['\"]([^'\"]*)['\"]")
LARAVEL_PREFIX = re.compile(r"prefix\(\s*['\"]([^'\"]+)['\"]")


def _laravel_files(repo):
    out = []
    src = "laravel-route-files"
    for path in sorted(_walk(os.path.join(repo, "routes"), (".php",))):
        stack = []
        depth = 0
        for line in _read(path).splitlines():
            group_here = "group(" in line
            ctx_auth = any(a for _, a, _ in stack)
            ctx_prefix = "/".join(p for _, _, p in stack if p)
            m = LARAVEL_CALL.search(line)
            if m and not group_here:
                verb, uri = m.group(1), m.group(2)
                auth = ctx_auth or bool(re.search(r"['\"]auth[:'\"]", line))
                full = "/".join(x for x in (ctx_prefix, uri.strip("/")) if x)
                base = "/" + full.strip("/")
                if verb in ("resource", "apiResource"):
                    for mm, suffix in (("GET", ""), ("POST", ""),
                                       ("GET", "/{id}"), ("PUT", "/{id}"),
                                       ("DELETE", "/{id}")):
                        out.append(_route(mm, base + suffix, auth, src))
                else:
                    methods = (["GET", "POST", "PUT", "PATCH", "DELETE"]
                               if verb == "any" else [verb.upper()])
                    for mm in methods:
                        out.append(_route(mm, base, auth, src))
            depth += line.count("{") - line.count("}")
            if group_here:
                pm = LARAVEL_PREFIX.search(line)
                stack.append((depth, bool(re.search(r"auth", line)),
                              pm.group(1).strip("/") if pm else ""))
            while stack and depth < stack[-1][0]:
                stack.pop()
    return _dedupe(out)


def _next_path(rel_dir):
    parts = []
    for seg in ([] if rel_dir == "." else rel_dir.split(os.sep)):
        if seg.startswith("(") or seg.startswith("@"):
            continue
        if seg.startswith("["):
            seg = "{%s}" % seg.strip("[].")
        parts.append(seg)
    return "/" + "/".join(parts)


def _next_routes(repo):
    out = []
    for root in ("app", os.path.join("src", "app")):
        base = os.path.join(repo, root)
        for path in _walk(base, (".tsx", ".ts", ".jsx", ".js")):
            kind = os.path.basename(path).split(".")[0]
            if kind not in ("page", "route"):
                continue
            url = _next_path(os.path.relpath(os.path.dirname(path), base))
            if kind == "page":
                out.append(_route("GET", url, False, "next-app-router"))
                continue
            methods = re.findall(
                r"export\s+(?:async\s+)?(?:function|const)\s+"
                r"(GET|POST|PUT|PATCH|DELETE|OPTIONS)\b", _read(path))
            for mm in methods or ["GET"]:
                out.append(_route(mm, url, False, "next-app-router"))
        if out:
            return _dedupe(out), "next-app-router"
    for root in ("pages", os.path.join("src", "pages")):
        base = os.path.join(repo, root)
        for path in _walk(base, (".tsx", ".ts", ".jsx", ".js")):
            rel = os.path.splitext(os.path.relpath(path, base))[0]
            parts = [("{%s}" % p.strip("[].") if p.startswith("[") else p)
                     for p in rel.split(os.sep)]
            if parts[-1].startswith("_"):
                continue
            if parts[-1] == "index":
                parts = parts[:-1]
            url = "/" + "/".join(parts)
            methods = ("GET", "POST", "PUT", "PATCH", "DELETE") \
                if parts and parts[0] == "api" else ("GET",)
            for mm in methods:
                out.append(_route(mm, url, False, "next-pages-router"))
        if out:
            return _dedupe(out), "next-pages-router"
    return [], None


GO_CALL = re.compile(
    r"\.(Get|Post|Put|Patch|Delete|GET|POST|PUT|PATCH|DELETE|HandleFunc|"
    r"Handle)\(\s*\"([^\"]+)\"")
RUST_ROUTE = re.compile(r"\.route\(\s*\"([^\"]+)\"\s*,\s*([^)]*)\)")
PY_DECOR = re.compile(
    r"@\w+\.(get|post|put|patch|delete)\(\s*['\"]([^'\"]+)['\"]")
PY_ROUTE = re.compile(r"@\w+\.route\(\s*['\"]([^'\"]+)['\"]([^)]*)\)")
DJANGO_PATH = re.compile(r"\b(?:path|re_path)\(\s*['\"]([^'\"]*)['\"]")
JS_CALL = re.compile(
    r"\b(?:app|router|server|fastify)\.(get|post|put|patch|delete)\(\s*"
    r"['\"]([^'\"]+)['\"]")


def _colon_params(uri):
    return re.sub(r":(\w+)", r"{\1}", uri)


def _backend_literals(repo):
    out = []
    src = "source-literals"
    for path in _walk(repo, (".go", ".rs", ".py", ".js", ".mjs", ".ts")):
        text = _read(path)
        if path.endswith(".go"):
            for verb, uri in GO_CALL.findall(text):
                uri = _colon_params(uri.split(" ")[-1])
                mm = "GET" if verb in ("HandleFunc", "Handle") else verb
                out.append(_route(mm, uri, False, src))
        elif path.endswith(".rs"):
            for uri, rest in RUST_ROUTE.findall(text):
                methods = [m.upper() for m in re.findall(
                    r"\b(get|post|put|patch|delete)\b", rest)] or ["GET"]
                for mm in methods:
                    out.append(_route(mm, _colon_params(uri), False, src))
        elif path.endswith(".py"):
            for verb, uri in PY_DECOR.findall(text):
                out.append(_route(verb, uri, False, src))
            for uri, rest in PY_ROUTE.findall(text):
                mm = re.findall(r"['\"](GET|POST|PUT|PATCH|DELETE)['\"]",
                                rest)
                for m in mm or ["GET"]:
                    out.append(_route(m, uri, False, src))
            if os.path.basename(path) == "urls.py":
                for uri in DJANGO_PATH.findall(text):
                    uri = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", uri)
                    if "(" not in uri:
                        out.append(_route("GET", "/" + uri, False, src))
        else:
            for verb, uri in JS_CALL.findall(text):
                out.append(_route(verb, _colon_params(uri), False, src))
    return _dedupe(out)


def _routes_file(path):
    try:
        data = json.loads(_read(path) or "")
    except ValueError:
        raise ValueError("invalid routes file %s: not valid JSON" % path)
    rows = data.get("routes") if isinstance(data, dict) else data
    if not isinstance(rows, list):
        raise ValueError("invalid routes file %s: expected a list of path "
                         "strings or route objects" % path)
    out = []
    for r in rows:
        if isinstance(r, str):
            r = {"method": "GET", "path": r}
        if not (isinstance(r, dict) and isinstance(r.get("path"), str)
                and isinstance(r.get("method", "GET"), str)):
            raise ValueError("invalid routes file %s: each entry must be a "
                             "path string or an object with a string \"path\""
                             % path)
        out.append(_route(r.get("method", "GET"), r["path"],
                          r.get("auth", False), "routes-file"))
    return _dedupe(out)


def discover_routes(repo, routes_file=None):
    if routes_file:
        return _routes_file(routes_file), "routes-file"
    found = _laravel_artisan(repo)
    if found:
        return found, "laravel-route-list"
    if os.path.isfile(os.path.join(repo, "composer.json")):
        found = _laravel_files(repo)
        if found:
            return found, "laravel-route-files"
    found, source = _next_routes(repo)
    if found:
        return found, source
    found = _backend_literals(repo)
    if found:
        return found, "source-literals"
    return [], "none"


def laravel_rules(repo):
    rules = {}
    for path in _walk(os.path.join(repo, "app"), (".php",), cap=2000):
        text = _read(path)
        for field, rule in re.findall(
                r"['\"](\w[\w.]*)['\"]\s*=>\s*['\"]([^'\"]+)['\"]", text):
            items = [r.strip() for r in rule.split("|")]
            if any(i.split(":")[0] in ("required", "string", "email", "min",
                                       "max", "integer", "numeric")
                   for i in items):
                rules.setdefault(field.split(".")[0], set()).update(items)
        for field, rule in re.findall(
                r"['\"](\w[\w.]*)['\"]\s*=>\s*\[([^\]]*)\]", text):
            items = re.findall(r"['\"]([^'\"]+)['\"]", rule)
            if any(i.split(":")[0] in ("required", "string", "email", "min",
                                       "max", "integer", "numeric")
                   for i in items):
                rules.setdefault(field.split(".")[0], set()).update(items)
    return rules


def zod_rules(repo):
    rules = {}
    for path in _walk(repo, (".ts", ".tsx"), cap=2000):
        text = _read(path)
        if "z.object" not in text:
            continue
        for field, chain in re.findall(r"\b(\w+)\s*:\s*z\.(\w+\(\)[^,\n}]*)",
                                       text):
            got = set()
            if ".email(" in chain:
                got.add("email")
            if chain.startswith("number"):
                got.add("numeric")
            for bound in ("min", "max"):
                m = re.search(r"\.%s\((\d+)" % bound, chain)
                if m:
                    got.add("%s:%s" % (bound, m.group(1)))
            if ".optional(" not in chain:
                got.add("required")
            rules.setdefault(field, set()).update(got)
    return rules


def check_target(url, staging):
    u = urlparse(url or "")
    if u.scheme not in ("http", "https") or not u.hostname:
        return "missing or invalid --base-url (http://127.0.0.1:PORT)"
    host = u.hostname.lower()
    local = host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or \
        host.endswith((".localhost", ".test", ".local"))
    if local:
        return None
    if not staging:
        return ("refusing remote host %s: rapid testing runs on local or "
                "staging only, never production. Pass --staging for a "
                "staging URL." % host)
    if u.scheme != "https":
        return "refusing plain-http staging host %s; use https" % host
    return None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def http(method, url, data=None, timeout=20):
    hdrs = {"User-Agent": "guided-rapid", "Accept": "*/*"}
    body = None
    if data is not None:
        from urllib.parse import urlencode
        body = urlencode(data).encode()
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, method=method, headers=hdrs)
    start = time.monotonic()
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            status, loc, err = resp.status, resp.headers.get("Location"), None
    except urllib.error.HTTPError as e:
        status, err = e.code, None
        loc = e.headers.get("Location") if e.headers else None
    except (urllib.error.URLError, OSError, ValueError) as e:
        status, loc, err = None, None, str(e)[:200]
    return {"status": status, "ms": int((time.monotonic() - start) * 1000),
            "location": loc, "error": err}


def layer1(base, routes, allow_writes, slow_ms):
    findings, rows = [], []
    for r in routes:
        method, path = r["method"], r["path"]
        row = {"method": method, "path": path, "auth": r.get("auth", False)}
        rows.append(row)
        if "{" in path or "<" in path or "*" in path:
            row.update(result="SKIP", reason="parameterized path")
            continue
        if method == "DELETE" or (method in WRITE_METHODS and is_destructive(
                path.replace("/", " ").replace("-", " "))):
            row.update(result="SKIP", reason="destructive method or path")
            continue
        if method in WRITE_METHODS and not allow_writes:
            row.update(result="SKIP", reason="write method; pass "
                       "--allow-writes on local/staging test data")
            continue
        res = http(method, urljoin(base + "/", path.lstrip("/")),
                   data={} if method in WRITE_METHODS else None)
        row.update(status=res["status"], ms=res["ms"],
                   guest_status=res["status"])
        problems = []
        st = res["status"]
        if st is None:
            problems.append(("unreachable", res["error"]))
        elif st >= 500:
            problems.append(("server_error", "HTTP %s" % st))
        elif r.get("auth") and st not in (301, 302, 303, 307, 308, 401, 403):
            problems.append(("missing_auth",
                             "auth route answered %s to a guest" % st))
        elif st == 404 and method == "GET":
            problems.append(("not_found", "listed route answered 404"))
        if method in WRITE_METHODS and st is not None and 200 <= st < 300:
            row["note"] = "empty write accepted with %s; check validation" % st
        if res["ms"] > slow_ms:
            row["slow"] = True
            findings.append({"kind": "slow", "method": method, "path": path,
                             "detail": "%d ms > %d ms" % (res["ms"], slow_ms),
                             "severity": "warning"})
        for kind, detail in problems:
            findings.append({"kind": kind, "method": method, "path": path,
                             "detail": detail, "severity": "error"})
        row["result"] = "FAIL" if problems else "PASS"
    hard = [f for f in findings if f["severity"] == "error"]
    ran = [r for r in rows if r.get("result") != "SKIP"]
    status = "FAIL" if hard else ("PASS" if ran else "SKIP")
    return {"status": status, "endpoints": rows, "findings": findings,
            "swept": len(ran), "skipped": len(rows) - len(ran)}


def browser_available():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return False, "python playwright not installed (pip install playwright)"
    try:
        with sync_playwright() as p:
            for kw in ({}, {"channel": "chrome"}):
                try:
                    b = p.chromium.launch(headless=True, **kw)
                    b.close()
                    return True, "ok"
                except Exception:
                    continue
    except Exception as e:
        return False, str(e)[:200]
    return False, "no Chromium or Chrome available for Playwright"


def _launch(p):
    try:
        return p.chromium.launch(headless=True)
    except Exception:
        return p.chromium.launch(headless=True, channel="chrome")


FIELDS_JS = """(form) => [...form.elements].filter(e => e.name && !e.disabled &&
  !['hidden','submit','button','reset','image'].includes((e.type||'').toLowerCase()))
  .map(e => ({name: e.name, tag: e.tagName.toLowerCase(),
    type: (e.getAttribute('type') || e.type || '').toLowerCase(),
    required: e.required || e.getAttribute('aria-required') === 'true',
    minlength: e.getAttribute('minlength'), maxlength: e.getAttribute('maxlength'),
    min: e.getAttribute('min'), max: e.getAttribute('max'),
    visible: !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length)}))"""

FORM_JS = """(form) => ({action: form.getAttribute('action') || location.pathname,
  method: (form.getAttribute('method') || 'get').toLowerCase(),
  submit_label: ([...form.querySelectorAll('button,input[type=submit]')]
    .map(b => b.innerText || b.value || '').join(' ')).trim(),
  id: form.id || ''})"""

LINKS_JS = """() => [...document.querySelectorAll('a[href]')].map(a => a.href)"""

CLICKABLES_JS = """() => [...document.querySelectorAll(
  'button, [role=button], [role=tab], summary, input[type=button]')]
  .map((el, i) => { el.setAttribute('data-rapid-id', String(i));
    return {i, label: (el.innerText || el.value || el.getAttribute('aria-label') ||
      el.getAttribute('title') || '').trim().slice(0, 60),
      type: (el.getAttribute('type') || '').toLowerCase(),
      in_form: !!el.closest('form'),
      visible: !!(el.offsetWidth || el.offsetHeight),
      disabled: !!el.disabled}; })"""

RESPONSIVE_JS = """() => {
  const meta = !!document.querySelector('meta[name=viewport]');
  let media = false;
  for (const s of document.styleSheets) { try { for (const r of s.cssRules) {
    if (r.media && /max-width|min-width/.test(r.media.mediaText)) media = true; } } catch (e) {} }
  const toggle = [...document.querySelectorAll('button, [role=button], label, summary')]
    .some(el => /menu|navigation|toggle|hamburger/i.test(
      (el.getAttribute('aria-label') || '') + ' ' + (el.className || '') + ' ' +
      (el.innerText || '')) || el.hasAttribute('aria-expanded'));
  return {viewport_meta: meta, media_queries: media, mobile_toggle: toggle};
}"""

OVERFLOW_JS = """() => {
  const vw = document.documentElement.clientWidth;
  let over = document.documentElement.scrollWidth - vw;
  for (const el of document.body.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    if (cs.position === 'fixed' || cs.visibility === 'hidden' || cs.display === 'none') continue;
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.right > vw + 1) over = Math.max(over, Math.round(r.right - vw));
  }
  return over;
}"""

TAP_JS = """() => [...document.querySelectorAll('a[href], button, input, select, [role=button]')]
  .filter(el => el.offsetWidth || el.offsetHeight)
  .map(el => { const r = el.getBoundingClientRect();
    return {label: (el.innerText || el.getAttribute('aria-label') || el.name ||
      el.tagName).trim().slice(0, 40), w: Math.round(r.width), h: Math.round(r.height)}; })"""


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "x"


class Browser:
    def __init__(self, base, shots_dir, rules):
        self.ctx_opts = {}
        self.base = base.rstrip("/")
        self.origin = urlparse(base).netloc
        self.shots = shots_dir
        self.rules = rules

    def path_of(self, url):
        u = urlparse(url)
        return (u.path or "/") + (("?" + u.query) if u.query else "")

    def same_origin(self, url):
        return urlparse(url).netloc == self.origin

    def shot(self, page, name):
        try:
            os.makedirs(self.shots, exist_ok=True)
            p = os.path.join(self.shots, _slug(name) + ".png")
            page.screenshot(path=p, full_page=True)
            return p
        except Exception:
            return None

    def watch(self, page, sink):
        page.on("console", lambda m: sink.append(
            {"kind": "console_error", "detail": m.text[:200]})
            if m.type == "error" and "Failed to load resource" not in m.text
            else None)
        page.on("pageerror", lambda e: sink.append(
            {"kind": "page_error", "detail": str(e)[:200]}))
        page.on("requestfailed", lambda r: sink.append(
            {"kind": "request_failed",
             "detail": ("%s %s" % (r.method, r.url))[:200]})
            if self.same_origin(r.url) else None)
        page.on("response", lambda r: sink.append(
            {"kind": "server_error" if r.status >= 500 else "client_error",
             "detail": "HTTP %s %s %s" % (r.status, r.request.method, r.url)})
            if self.same_origin(r.url) and r.status >= 400 and
            (r.status >= 500 or r.request.resource_type == "document")
            else None)

    def visit(self, page, path, sink):
        url = urljoin(self.base + "/", path.lstrip("/"))
        start = time.monotonic()
        try:
            resp = page.goto(url, wait_until="load", timeout=20000)
            try:
                page.wait_for_load_state("networkidle", timeout=3000)
            except Exception:
                pass
            status = resp.status if resp else None
        except Exception as e:
            sink.append({"kind": "navigation_failed", "detail": str(e)[:200]})
            status = None
        return status, int((time.monotonic() - start) * 1000)

    def value_for(self, f, mode):
        name = f["name"].lower().split("[")[0]
        rules = self.rules.get(f["name"].split("[")[0], set())
        typ = f["type"]
        if mode == "invalid":
            if typ == "email" or "email" in name or "email" in rules:
                return "not-an-email"
            if typ in ("number", "range") or rules & {"numeric", "integer"}:
                return "abc"
            if typ == "url":
                return "not a url"
            limit = int(f["maxlength"]) if f.get("maxlength") else 0
            for r in rules:
                m = re.match(r"max:(\d+)", r)
                if m:
                    limit = max(limit, int(m.group(1)))
            return "x" * (limit + 5 if limit else 300)
        if typ == "email" or "email" in name or "email" in rules:
            return os.environ.get("RAPID_LOGIN_EMAIL",
                                  "rapid.tester@example.test")
        if typ == "password" or "password" in name:
            return os.environ.get("RAPID_LOGIN_PASSWORD", "RapidTest!2026x")
        if typ in ("number", "range") or rules & {"numeric", "integer"}:
            try:
                return str(int(float(f["min"]))) if f.get("min") else "20"
            except ValueError:
                return "20"
        if typ == "tel" or "phone" in name:
            return "09171234567"
        if typ == "url":
            return "https://example.test/"
        if typ == "date":
            return "2026-01-15"
        if typ == "datetime-local":
            return "2026-01-15T10:00"
        if typ == "time":
            return "10:00"
        if typ == "month":
            return "2026-01"
        if typ == "color":
            return "#336699"
        n = 0
        if f.get("minlength"):
            n = int(f["minlength"])
        for r in rules:
            m = re.match(r"min:(\d+)", r)
            if m:
                n = max(n, int(m.group(1)))
        val = "Rapid test entry"
        while len(val) < n:
            val += " rapid"
        caps = [int(f["maxlength"])] if f.get("maxlength") else []
        caps += [int(m.group(1)) for m in
                 (re.match(r"max:(\d+)", r) for r in rules) if m]
        if caps:
            val = val[:min(caps)] or "R"
        return val

    def fill(self, form, fields, mode):
        filled = []
        for f in fields:
            loc = form.locator('[name="%s"]' % f["name"]).first
            try:
                if f["type"] == "file":
                    continue
                if f["tag"] == "select":
                    opts = [o for o in (f.get("options") or []) if o]
                    if mode == "valid" and opts:
                        loc.select_option(opts[0])
                        filled.append(f["name"])
                    continue
                if f["type"] in ("checkbox", "radio"):
                    if mode == "valid":
                        loc.check(timeout=2000)
                        filled.append(f["name"])
                    elif mode == "empty":
                        loc.uncheck(timeout=1000)
                    continue
                if not f["visible"]:
                    continue
                loc.fill("" if mode == "empty" else self.value_for(f, mode),
                         timeout=2000)
                if mode == "valid":
                    filled.append(f["name"])
            except Exception:
                continue
        return filled

    def errors_visible(self, page):
        for sel in ERROR_SELECTORS:
            try:
                loc = page.locator(sel)
                for i in range(min(loc.count(), 20)):
                    el = loc.nth(i)
                    if el.is_visible() and (el.inner_text() or "").strip():
                        return True
            except Exception:
                continue
        return False

    def html5_invalid(self, page):
        try:
            return page.evaluate(
                "() => [...document.querySelectorAll('input,select,textarea')]"
                ".some(e => e.willValidate && !e.checkValidity())")
        except Exception:
            return False

    def submit(self, page, form):
        btn = form.locator("button[type=submit], input[type=submit], "
                           "button:not([type])").first
        responses = []

        def handler(r):
            if r.request.resource_type in ("document", "fetch", "xhr"):
                responses.append(r.status)
        page.on("response", handler)
        try:
            if btn.count():
                btn.click(timeout=5000)
            else:
                form.evaluate("f => f.requestSubmit ? f.requestSubmit() "
                              ": f.submit()")
        except Exception as e:
            responses.append("click-failed: %s" % str(e)[:80])
        try:
            page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:
            pass
        page.wait_for_timeout(300)
        page.remove_listener("response", handler)
        return responses

    def exercise_form(self, page, path, index, allow_writes, viewport):
        form = page.locator("form").nth(index)
        meta = form.evaluate(FORM_JS)
        label = " ".join((meta["submit_label"], meta["action"], meta["id"]))
        rec = {"page": path, "action": meta["action"],
               "method": meta["method"], "label": meta["submit_label"][:60],
               "viewport": viewport, "filled": False, "submitted": False,
               "success_verified": False, "validation_verified": False,
               "reason": None}
        fields = form.evaluate(FIELDS_JS)
        names = " ".join(f["name"].lower() for f in fields)
        if is_destructive(label) or re.search(
                r"card|cvv|cvc|payment|stripe", names + " " + label.lower()):
            rec["reason"] = "destructive or payment form; skipped"
            rec["skipped"] = True
            return rec
        if not allow_writes:
            rec["reason"] = ("form submits data; pass --allow-writes on "
                             "local/staging test data")
            rec["skipped"] = True
            return rec
        if any(f["type"] == "file" and f["required"] for f in fields):
            rec["reason"] = "required file upload; cover it in a Layer 3 flow"
            rec["skipped"] = True
            return rec
        before = self.path_of(page.url)
        filled = self.fill(form, fields, "valid")
        rec["filled"] = bool(filled) or not fields
        rec["filled_fields"] = filled
        statuses = self.submit(page, form)
        rec["submitted"] = True
        rec["valid_statuses"] = statuses
        codes = [s for s in statuses if isinstance(s, int)]
        after = self.path_of(page.url)
        try:
            body = page.inner_text("body")
        except Exception:
            body = ""
        errs = self.errors_visible(page)
        ok_status = bool(codes) and all(s < 400 for s in codes)
        markers = [self.value_for(f, "valid") for f in fields
                   if f["name"] in filled and f["type"] not in
                   ("checkbox", "radio", "password")]
        rec["success_verified"] = bool(ok_status and not errs and (
            after != before or SUCCESS_TEXT.search(body) or
            any(m and len(m) >= 4 and m in body for m in markers)))
        if any(s >= 500 for s in codes):
            rec["reason"] = "valid submit hit a 5xx"
        elif not rec["success_verified"]:
            rec["reason"] = "valid submit showed no redirect, flash, or " \
                            "saved value (or showed an error)"
        val_ok, val_detail = True, []
        probe = page.context.browser.new_context(**self.ctx_opts)
        page = probe.new_page()
        try:
            for mode in ("empty", "invalid"):
                self.visit(page, path, [])
                forms = page.locator("form")
                if forms.count() <= index:
                    val_ok = False
                    val_detail.append("%s: form gone after reload" % mode)
                    continue
                form = forms.nth(index)
                form.evaluate("f => { f.noValidate = true; }")
                fields = form.evaluate(FIELDS_JS)
                if mode == "empty":
                    self.fill(form, fields, "empty")
                else:
                    self.fill(form, fields, "valid")
                    bad = [f for f in fields if f["tag"] != "select"
                           and f["type"] not in ("checkbox", "radio")]
                    for f in bad:
                        try:
                            form.locator('[name="%s"]' % f["name"]).first.evaluate(
                                "e => { e.removeAttribute('maxlength'); "
                                "e.removeAttribute('pattern'); }")
                        except Exception:
                            pass
                    self.fill(form, bad, "invalid")
                st = [s for s in self.submit(page, form) if isinstance(s, int)]
                if any(s >= 500 for s in st):
                    val_ok = False
                    val_detail.append("%s submit hit 5xx" % mode)
                    continue
                native_block = self.html5_invalid(page) and not st
                rejected = any(400 <= s < 500 for s in st) or \
                    self.errors_visible(page) or native_block
                if not rejected:
                    val_ok = False
                    val_detail.append("%s submit was accepted without a "
                                      "validation message" % mode)
        finally:
            probe.close()
        rec["validation_verified"] = val_ok
        if val_detail:
            rec["validation_detail"] = val_detail
        return rec


def detect_native(repo):
    pkg = _read(os.path.join(repo, "package.json"))
    pubspec = _read(os.path.join(repo, "pubspec.yaml"))
    if "flutter" in pubspec:
        return "flutter"
    if '"react-native"' in pkg and '"react-native-web"' not in pkg:
        return "react-native"
    if '"@ionic/' in pkg:
        return "ionic"
    return None


def load_flows(opts):
    path = opts.get("flows")
    if not path:
        for cand in ("docs/rapid-flows.json", "rapid-flows.json",
                     "tests/rapid-flows.json"):
            full = os.path.join(opts["repo"], cand)
            if os.path.isfile(full):
                path = full
                break
    if not path or not os.path.isfile(path):
        return None
    data = json.loads(_read(path) or "{}")
    return data.get("flows", data) if isinstance(data, dict) else data


def open_mobile_menu(page):
    try:
        toggles = page.locator(
            "button[aria-expanded], [aria-label*=menu i], .hamburger, "
            "button[data-toggle], ion-menu-button")
        for i in range(min(toggles.count(), 3)):
            t = toggles.nth(i)
            if t.is_visible():
                t.click(timeout=2000)
                page.wait_for_timeout(200)
                return True
    except Exception:
        pass
    return False


def mobile_checks(page, br, key, vp):
    found = []
    try:
        over = page.evaluate(OVERFLOW_JS)
        if over > 1:
            found.append({"kind": "horizontal_overflow", "path": key,
                          "viewport": vp, "severity": "error",
                          "detail": "%d px wider than the viewport" % over,
                          "screenshot": br.shot(page, "%s-%s-overflow" % (
                              vp, key))})
        small = [t for t in page.evaluate(TAP_JS)
                 if t["w"] < 24 or t["h"] < 24]
        if small:
            found.append({"kind": "small_tap_target", "path": key,
                          "viewport": vp, "severity": "warning",
                          "detail": ", ".join("%s (%dx%d)" % (
                              t["label"], t["w"], t["h"])
                              for t in small[:5])})
    except Exception:
        pass
    return found


def crawl(br, ctx, seeds, vres, opts, discovered, vp):
    page = ctx.new_page()
    queue, seen = list(dict.fromkeys(seeds)), set()
    mobile = vp != "desktop"
    while queue and len(seen) < opts["max_pages"]:
        key = queue.pop(0).split("#")[0]
        if key in seen:
            continue
        seen.add(key)
        sink = []
        br.watch(page, sink)
        status, ms = br.visit(page, key, sink)
        final = br.path_of(page.url)
        vres["pages"].append({"path": key, "status": status, "ms": ms,
                              "final": final})
        discovered.add(key)
        try:
            for href in page.evaluate(LINKS_JS):
                if br.same_origin(href):
                    lp = urlparse(href).path or "/"
                    if lp not in seen and not re.search(
                            r"\.(pdf|zip|csv|png|jpe?g|svg)$", lp, re.I):
                        queue.append(lp)
        except Exception:
            pass
        if mobile:
            open_mobile_menu(page)
        try:
            clicks = page.evaluate(CLICKABLES_JS)
        except Exception:
            clicks = []
        for c in clicks:
            if not c["visible"] or c["disabled"]:
                continue
            if is_destructive(c["label"]):
                vres["skipped_destructive"].append(
                    {"page": key, "label": c["label"]})
                continue
            if c["in_form"] and c["type"] in ("submit", ""):
                continue
            before = len(sink)
            try:
                page.locator('[data-rapid-id="%d"]' % c["i"]).first.click(
                    timeout=3000)
                page.wait_for_timeout(250)
            except Exception as e:
                vres["clicks"].append({"page": key, "label": c["label"],
                                       "result": "not_clickable",
                                       "detail": str(e)[:100]})
                continue
            new = sink[before:]
            vres["clicks"].append({"page": key, "label": c["label"],
                                   "result": "FAIL" if new else "PASS"})
            try:
                page.keyboard.press("Escape")
            except Exception:
                pass
            if br.path_of(page.url) != final:
                br.visit(page, key, sink)
                if mobile:
                    open_mobile_menu(page)
        try:
            n_forms = page.locator("form").count()
        except Exception:
            n_forms = 0
        for i in range(n_forms):
            br.visit(page, key, [])
            rec_f = br.exercise_form(page, key, i, opts["allow_writes"], vp)
            vres["forms"].append(rec_f)
            if rec_f.get("skipped"):
                continue
            for ok, kind in ((rec_f["success_verified"], "form_success"),
                             (rec_f["validation_verified"],
                              "form_validation")):
                if not ok:
                    vres["findings"].append({
                        "kind": kind, "path": key, "viewport": vp,
                        "severity": "error",
                        "detail": "; ".join(rec_f.get(
                            "validation_detail", [])) or
                        rec_f.get("reason") or "not verified",
                        "screenshot": br.shot(page, "%s-%s-form%d-%s" % (
                            vp, key, i, kind))})
        if n_forms:
            br.visit(page, key, [])
        try:
            sig = page.evaluate(RESPONSIVE_JS)
            for k, v in sig.items():
                if v:
                    RESPONSIVE_SEEN[k] = True
        except Exception:
            pass
        if mobile:
            vres["findings"].extend(mobile_checks(page, br, key, vp))
        for s in sink:
            s = dict(s, path=key, viewport=vp,
                     severity="warning" if s["kind"] == "client_error"
                     else "error")
            if s["severity"] == "error":
                s["screenshot"] = br.shot(page, "%s-%s-%s" % (vp, key,
                                                              s["kind"]))
            vres["findings"].append(s)
        if ms > opts["slow_ms"]:
            vres["findings"].append({"kind": "slow", "path": key,
                                     "viewport": vp, "severity": "warning",
                                     "detail": "%d ms" % ms})
        sink.clear()
    page.close()


def run_flows(br, ctx, flows, vp):
    results = []
    for flow in flows:
        page = ctx.new_page()
        sink = []
        br.watch(page, sink)
        res = {"name": flow.get("name", "flow"), "viewport": vp,
               "status": "PASS", "steps": []}
        for step in flow.get("steps", []):
            try:
                if "goto" in step:
                    br.visit(page, step["goto"], sink)
                elif "fill" in step:
                    page.fill(step["fill"],
                              os.path.expandvars(str(step.get("value", ""))),
                              timeout=5000)
                elif "click" in step:
                    page.click(step["click"], timeout=5000)
                    try:
                        page.wait_for_load_state("networkidle", timeout=4000)
                    except Exception:
                        pass
                elif "select" in step:
                    page.select_option(step["select"], step.get("value"))
                elif "expect_url" in step:
                    page.wait_for_timeout(200)
                    if step["expect_url"] not in br.path_of(page.url):
                        raise AssertionError("url is %s, expected %s" % (
                            br.path_of(page.url), step["expect_url"]))
                elif "expect_text" in step:
                    page.get_by_text(step["expect_text"]).first.wait_for(
                        timeout=5000)
                elif "expect_no_text" in step:
                    if page.get_by_text(step["expect_no_text"]).count():
                        raise AssertionError("unexpected text %r" %
                                             step["expect_no_text"])
                res["steps"].append({"step": step, "result": "PASS"})
            except Exception as e:
                res["status"] = "FAIL"
                res["steps"].append({"step": step, "result": "FAIL",
                                     "detail": str(e).splitlines()[0][:200]})
                res["screenshot"] = br.shot(page, "%s-flow-%s" % (
                    vp, res["name"]))
                break
        runtime = [s for s in sink if s["kind"] in ("server_error",
                                                    "page_error")]
        if runtime and res["status"] == "PASS":
            res["status"] = "FAIL"
            res["runtime_errors"] = runtime
        results.append(res)
        page.close()
    return results


def run_browser_layers(opts, routes, layers):
    from playwright.sync_api import sync_playwright
    base = opts["base_url"].rstrip("/")
    out = {"viewports": {}, "responsive": {}}
    rules = laravel_rules(opts["repo"])
    for k, v in zod_rules(opts["repo"]).items():
        rules.setdefault(k, set()).update(v)
    br = Browser(base, os.path.join(opts["receipts"], "screenshots"), rules)
    flows = load_flows(opts)
    with sync_playwright() as p:
        browser = _launch(p)

        ctx_opts = {}
        for device in ("Desktop Chrome",) + MOBILE_DEVICES:
            kw = dict(p.devices[device]) if device != "Desktop Chrome" else \
                {"viewport": {"width": 1280, "height": 800}}
            if opts.get("storage_state"):
                kw["storage_state"] = opts["storage_state"]
            ctx_opts[device] = kw

        def new_ctx(device):
            return browser.new_context(**ctx_opts[device])

        seeds = ["/"] + [r["path"] for r in routes if r["method"] == "GET"
                         and "{" not in r["path"]
                         and not r["path"].startswith("/api")]
        ctx = new_ctx("Desktop Chrome")
        page = ctx.new_page()
        br.visit(page, "/", [])
        try:
            sig = page.evaluate(RESPONSIVE_JS)
        except Exception:
            sig = {"viewport_meta": False, "media_queries": False,
                   "mobile_toggle": False}
        ctx.close()
        discovered = set()

        def run_vp(vp, device):
            vres = {"device": device, "pages": [], "clicks": [],
                    "skipped_destructive": [], "forms": [], "findings": []}
            ctx = new_ctx(device)
            br.ctx_opts = dict(ctx_opts[device])
            if "2" in layers:
                crawl(br, ctx, seeds, vres, opts, discovered, vp)
            if "3" in layers and flows:
                vres["flows"] = run_flows(br, ctx, flows, vp)
            ctx.close()
            out["viewports"][vp] = vres

        run_vp("desktop", "Desktop Chrome")
        merged = {k: bool(sig.get(k) or RESPONSIVE_SEEN.get(k))
                  for k in ("viewport_meta", "media_queries",
                            "mobile_toggle")}
        out["responsive"] = dict(merged, responsive=any(merged.values()))
        if opts["viewports"] == "all" or (
                opts["viewports"] == "auto" and any(merged.values())):
            for d in MOBILE_DEVICES:
                run_vp(d.lower().replace(" ", "-"), d)
        browser.close()
    out["pages"] = sorted(discovered)
    return out


def key_of(path):
    segs = [s for s in path.split("?")[0].split("/") if s]
    if segs and segs[0] == "api" and len(segs) > 1:
        return "api/" + segs[1]
    return segs[0] if segs else "home"


def build_inventory(routes, l1, viewports):
    feats = {}

    def add(name, source):
        f = feats.setdefault(name, {"feature": name, "sources": set(),
                                    "tested": False, "reasons": set()})
        f["sources"].add(source)
        return f

    for r in routes:
        add(key_of(r["path"]), "route")
    if l1:
        for row in l1["endpoints"]:
            f = add(key_of(row["path"]), "route")
            if row.get("result") in ("PASS", "FAIL"):
                f["tested"] = True
            else:
                f["reasons"].add("endpoint %s %s skipped: %s" % (
                    row["method"], row["path"], row.get("reason")))
    for vp, v in viewports.items():
        for p in v["pages"]:
            f = add(key_of(p["path"]), "page")
            if p.get("status") is not None and p["status"] < 400:
                f["tested"] = True
            if p.get("final") and p["final"].split("?")[0] != p["path"]:
                f["reasons"].add("redirected to %s (login?)" % p["final"])
        for fm in v["forms"]:
            f = add(key_of(fm["page"]), "form")
            if fm.get("skipped"):
                f["reasons"].add("form %s skipped: %s" % (
                    fm.get("action"), fm.get("reason")))
            elif fm["success_verified"] and fm["validation_verified"]:
                f["tested"] = True
    inv = []
    for k in sorted(feats):
        f = feats[k]
        item = {"feature": k, "sources": sorted(f["sources"]),
                "coverage": "tested" if f["tested"] else "skipped"}
        if not f["tested"]:
            item["reason"] = "; ".join(sorted(f["reasons"])) or \
                "not reached by any layer"
        elif f["reasons"]:
            item["notes"] = sorted(f["reasons"])
        inv.append(item)
    return inv


def parse_args(args):
    opts = {"base_url": None, "repo": ".", "layers": ["1", "2", "3"],
            "routes": None, "flows": None, "staging": False,
            "allow_writes": False, "viewports": "auto",
            "storage_state": None, "slow_ms": 2000, "max_pages": 40,
            "receipts": None}
    flags = {"--staging": "staging", "--allow-writes": "allow_writes"}
    vals = {"--base-url": "base_url", "--repo": "repo", "--routes": "routes",
            "--flows": "flows", "--viewports": "viewports",
            "--storage-state": "storage_state", "--receipts": "receipts"}
    i = 0
    while i < len(args):
        a = args[i]
        if a in flags:
            opts[flags[a]] = True
            i += 1
        elif a in vals and i + 1 < len(args):
            opts[vals[a]] = args[i + 1]
            i += 2
        elif a == "--layers" and i + 1 < len(args):
            opts["layers"] = [x.strip() for x in args[i + 1].split(",")]
            i += 2
        elif a in ("--slow-ms", "--max-pages") and i + 1 < len(args):
            opts[a[2:].replace("-", "_")] = int(args[i + 1])
            i += 2
        else:
            raise ValueError("unknown or incomplete argument: %s" % a)
    opts["repo"] = os.path.abspath(opts["repo"])
    return opts


def main(args):
    if "--help" in args or "-h" in args:
        print(__doc__.strip())
        return 0
    try:
        opts = parse_args(args)
    except ValueError as e:
        print("RAPID: FAIL\n%s" % e)
        return 1
    problem = check_target(opts["base_url"], opts["staging"])
    if problem:
        print("RAPID: FAIL\n%s" % problem)
        print("EVIDENCE: rapid target check -> FAIL (%s)" % problem)
        return 1
    run_id = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    receipts = opts["receipts"] or os.path.join(opts["repo"],
                                                "guided-receipts", run_id)
    opts["receipts"] = receipts
    base = opts["base_url"].rstrip("/")
    reach = http("GET", base + "/")
    try:
        routes, source = discover_routes(opts["repo"], opts["routes"])
    except ValueError as e:
        print("RAPID: FAIL %s" % e)
        print("EVIDENCE: guided_run.py rapid -> FAIL (%s)" % e)
        return 1
    receipt = {"tool": "guided-run rapid", "base_url": base,
               "route_source": source, "routes": routes, "layers": {},
               "viewports": {}, "features": []}
    native = detect_native(opts["repo"])
    if native == "ionic":
        receipt["mobile_note"] = ("Ionic web build (ionic serve) is covered "
                                  "by these Playwright layers.")
    elif native in ("flutter", "react-native"):
        receipt["mobile_note"] = ("%s native build: Playwright does not "
                                  "cover it; see the mobile guidance "
                                  "(integration_test / Patrol / Maestro)."
                                  % native)
    layers = opts["layers"]
    l1 = None
    if reach["status"] is None:
        for n in layers:
            receipt["layers"][n] = {"status": "SKIP",
                                    "reason": "app not reachable at %s: %s"
                                    % (base, reach["error"])}
    else:
        if "1" in layers:
            l1 = layer1(base, routes, opts["allow_writes"], opts["slow_ms"])
            if not routes:
                l1["note"] = "no routes discovered; pass --routes"
                l1["status"] = "SKIP" if l1["status"] == "SKIP" else \
                    l1["status"]
            receipt["layers"]["1"] = l1
        need_browser = "2" in layers or "3" in layers
        ok, why = browser_available() if need_browser else (False, "")
        if need_browser and not ok:
            for n in ("2", "3"):
                if n in layers:
                    receipt["layers"][n] = {"status": "SKIP", "reason": why}
        elif need_browser:
            bout = run_browser_layers(opts, routes, layers)
            receipt["viewports"] = bout["viewports"]
            receipt["responsive"] = bout["responsive"]
            vps = bout["viewports"]
            if "2" in layers:
                findings = [f for v in vps.values() for f in v["findings"]]
                hard = [f for f in findings if f["severity"] == "error"]
                receipt["layers"]["2"] = {
                    "status": "FAIL" if hard else "PASS",
                    "pages": [p for v in vps.values() for p in v["pages"]],
                    "findings": findings,
                    "skipped_destructive": [
                        s for v in vps.values()
                        for s in v["skipped_destructive"]],
                    "forms": [f for v in vps.values() for f in v["forms"]]}
            if "3" in layers:
                if not load_flows(opts):
                    receipt["layers"]["3"] = {
                        "status": "SKIP",
                        "reason": "no critical-flow specs "
                                  "(docs/rapid-flows.json); correctness "
                                  "not proven"}
                else:
                    results = [f for v in vps.values()
                               for f in v.get("flows", [])]
                    receipt["layers"]["3"] = {
                        "status": "FAIL" if any(f["status"] == "FAIL"
                                                for f in results)
                        else "PASS", "flows": results}
    receipt["features"] = build_inventory(routes, l1, receipt["viewports"])
    statuses = [l["status"] for l in receipt["layers"].values()]
    overall = "FAIL" if "FAIL" in statuses else (
        "PASS" if "PASS" in statuses else "SKIP")
    receipt["status"] = overall
    l3 = receipt["layers"].get("3", {}).get("status")
    receipt["correctness"] = ("proven by Layer 3 flows" if l3 == "PASS" else
                              "not proven (Layer 3 %s)" % (l3 or "not run"))
    try:
        os.makedirs(receipts, exist_ok=True)
        rpath = os.path.join(receipts, "rapid.json")
        with open(rpath, "w", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2, default=sorted)
    except OSError:
        rpath = None
    report(receipt, rpath, source)
    return 1 if overall == "FAIL" else 0


def report(rc, rpath, source):
    print("Rapid test: %s (routes from %s)" % (rc["base_url"], source))
    if rc.get("mobile_note"):
        print("  mobile: %s" % rc["mobile_note"])
    if rc.get("responsive"):
        print("  responsive: %s" % rc["responsive"].get("responsive"))
    for n in sorted(rc["layers"]):
        l = rc["layers"][n]
        extra = l.get("reason") or l.get("note") or ""
        if n == "1" and "swept" in l:
            extra = "%d swept, %d skipped, %d findings" % (
                l["swept"], l["skipped"], len(l["findings"]))
        if n == "2" and "pages" in l:
            extra = "%d page visits, %d forms, %d findings across %s" % (
                len(l["pages"]), len(l["forms"]), len(l["findings"]),
                ", ".join(rc["viewports"]))
        print("  Layer %s: %s %s" % (n, l["status"], extra))
        for f in l.get("findings", []):
            if f.get("severity") == "error":
                where = f.get("path") or "%s %s" % (f.get("method"),
                                                    f.get("path"))
                print("    - [%s] %s %s: %s%s" % (
                    f.get("viewport", "http"), f["kind"], where,
                    f.get("detail"),
                    " (screenshot %s)" % f["screenshot"]
                    if f.get("screenshot") else ""))
        for fm in l.get("forms", []):
            print("    form %s [%s] %s: filled=%s submitted=%s "
                  "success_verified=%s validation_verified=%s%s" % (
                      fm["page"], fm["viewport"], fm["action"], fm["filled"],
                      fm["submitted"], fm["success_verified"],
                      fm["validation_verified"],
                      " (%s)" % fm["reason"] if fm.get("reason") else ""))
        for fl in l.get("flows", []):
            print("    flow %s [%s]: %s" % (fl["name"], fl["viewport"],
                                            fl["status"]))
    if rc["features"]:
        print("  Feature inventory:")
        for f in rc["features"]:
            print("    - %s: %s%s" % (f["feature"], f["coverage"],
                                      " (%s)" % f["reason"]
                                      if f.get("reason") else ""))
    print("  Correctness: %s. Layers 1-2 prove nothing is broken; only "
          "Layer 3 proves correctness." % rc["correctness"])
    print("RAPID: %s%s" % (rc["status"],
                           "\nreceipt: %s" % rpath if rpath else ""))
    print("EVIDENCE: guided_run.py rapid -> %s (%s)" % (
        rc["status"], "; ".join("L%s %s" % (n, rc["layers"][n]["status"])
                                for n in sorted(rc["layers"]))))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
