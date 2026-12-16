# Rapid testing (guided-verify lane)

Rapid testing drives the running web app or website the way a user and a client would, and reports what is broken, per feature, per form, and per viewport.

**What each layer proves**
- Layer 1 and Layer 2 prove nothing is broken: no crashes, no 500s, no dead pages, no console errors, no missing auth.
- Layers 1-2 find breakage; only Layer 3 proves correctness. A green Layer 1-2 run never means the feature does the right thing.

## Command

```bash
python ~/.guided/scripts/guided_run.py rapid --base-url http://127.0.0.1:8000 --repo .
```

Start the app first (`php artisan serve`, `npm run dev`, `python manage.py runserver`, ...). The harness prints one line per layer, the feature inventory, per-form results, `RAPID: PASS|FAIL|SKIP`, and the `EVIDENCE:` line. The JSON receipt is `guided-receipts/<run-id>/rapid.json`; failure screenshots go beside it in `screenshots/`.

| Flag | Meaning |
|------|---------|
| `--layers 1,2,3` | Run a subset (default all three) |
| `--routes FILE` | Route list JSON when discovery misses routes: route objects `[{"method":"GET","path":"/x","auth":true}]`, plain path strings `["/", "/about"]` (treated as GET), or a mix |
| `--flows FILE` | Critical-flow specs (default `docs/rapid-flows.json`) |
| `--allow-writes` | Let Layer 1 probe write endpoints and Layer 2 submit forms. Local/staging test data only |
| `--staging` | Allow a remote **staging** host over https. Never production |
| `--viewports auto\|desktop\|all` | `auto` adds mobile emulation when the app looks responsive |
| `--storage-state FILE` | Playwright saved login state, so signed-in pages are crawled as the test user |
| `--slow-ms N` | Slow-response threshold (default 2000) |
| `--max-pages N` | Crawl cap per viewport (default 40) |

## Safety

- Local by default. A remote host is refused unless `--staging` is passed, and then only over https. Run on local or staging only, never production or production data.
- Use a test account. Credentials in flows come from environment variables (`"$RAPID_PASSWORD"`), never written into the spec.
- Destructive or payment actions (delete, logout, pay, checkout, reset, ...) are skipped and listed. DELETE endpoints are never swept.
- Write endpoints and form submits run only with `--allow-writes`.
- Login forms are filled with `RAPID_LOGIN_EMAIL` and `RAPID_LOGIN_PASSWORD` from the environment when set; otherwise generated values are used and the login form will usually fail.

## Feature inventory

Before the layers, the lane builds a feature list from routes, crawled pages, navigation links, and forms. After the run, each feature is `tested` or `skipped` with a reason (write endpoint without `--allow-writes`, parameterized path, form skipped as destructive, redirected to login, not reached). A skipped feature is a gap to close or explain, not a pass.

## Layer 1: endpoint sweep (no browser)

Route discovery, in order:
- Laravel PHP: `php artisan route:list --json` (auth middleware marks protected routes). If artisan cannot run, `routes/*.php` is parsed, including `auth` middleware groups and prefixes.
- Next.js: `app/**/page.*` and `app/**/route.*` (exported `GET`, `POST`, ...), or `pages/`.
- Go / Laravel Go, Rust / Laravel Rust, Express-style JS, Flask/FastAPI decorators, Django `urls.py`: route literals in source.
- Anything else: pass `--routes`.

Checks per route: GET routes answer without 5xx or 404; routes marked `auth` redirect to login or answer 401/403 to a guest (a 200 is `missing_auth`); write routes, with `--allow-writes`, get an empty body and must not 5xx (a 2xx on empty input is noted as a validation gap); responses slower than `--slow-ms` are flagged. Parameterized paths are skipped and listed.

## Layer 2: browser crawl, click-through, forms (Playwright)

Uses the Python Playwright package with headless Chromium (or installed Chrome). Install once: `pip install playwright && playwright install chromium`. If Playwright is missing, Layer 2 and 3 report SKIP with the reason, never PASS. Playwright MCP is optional for manual exploration; the receipt comes from the shell command so OpenCode, Kiro, Grok, Zed, Codex, and DeepSeek Harness (dsh) behave the same.

### Codex sandbox notes

Rapid testing needs a writable shell under Codex (default `sandbox_mode = "workspace-write"`, `approval_policy = "on-request"` in `~/.codex/config.toml`). Layer 1 talks to the local app over HTTP; Layers 2–3 need the browser plus that same loopback. Workspace-write keeps outbound network off unless you enable it:

```toml
[sandbox_workspace_write]
network_access = true
```

Without that (or an equivalent permission-profile network grant that allows `localhost` / `127.0.0.1`), localhost and staging probes fail — report SKIP with the host limit, never PASS. The one-time `pip install playwright && playwright install chromium` usually needs network and may prompt for approval; if install is refused or Playwright stays missing, Layers 2–3 stay SKIP. Optional Playwright MCP (`mcp/codex-config.toml`, disabled by default) is for manual exploration only; the evidence line still comes from `guided_run.py rapid`.

### DeepSeek Harness (dsh) sandbox notes

Rapid testing needs a writable shell under dsh (factory default permission preset `workspace-write` + approval `ask` in `~/.dsh/settings.yaml`, or `DSH_PERMISSION_MODE`). The dsh sandbox confines **filesystem** effects only — it does not gate network — so localhost/staging probes do not need a Codex-style `network_access` toggle. Approval `ask` may still prompt for shell/install steps; a refused command or missing Playwright → Layers 2–3 SKIP, never PASS. Optional Playwright MCP (`mcp/dsh-cordis.patch.yml`, `disabled: true` by default) is for manual exploration only; the evidence line still comes from `guided_run.py rapid`.

- **Crawl**: start at `/`, follow same-origin links, add GET pages from the route list. Records document 4xx/5xx, failed same-origin requests, console errors, and uncaught page errors. Screenshot on each error.
- **Click-through**: every visible button, `role=button`, tab, and `summary` is clicked; destructive labels are skipped and listed. New console or page errors after a click fail that click.
- **Forms, fully exercised** (needs `--allow-writes`):
  1. Fill every field with valid test data derived from the input `type`, `name`, `required`, `minlength`/`maxlength`, `min`/`max`, select options, plus Laravel FormRequest rules and zod schema fields found in the repo. Submit.
  2. Success is verified by a redirect or URL change, a success/flash message, or the submitted value appearing on the page, with no 5xx and no visible error.
  3. In a fresh browser context (so a login cannot leak a session), submit the form empty, then with invalid values, with native HTML validation disabled so the server rules are exercised. Each must be rejected with a validation message or 4xx, and must not 5xx.
  4. Per form: `filled`, `submitted`, `success_verified`, `validation_verified`.
- Forms that delete, log out, or pay are skipped. Required file uploads are left to a Layer 3 flow.

## Layer 3: critical-flow specs

A small set of written flows for the features that matter (login, create a record and see it in the list, checkout on staging with a test card). Keep them in `docs/rapid-flows.json`:

```json
{"flows": [{"name": "create order appears in list", "steps": [
  {"goto": "/login"},
  {"fill": "input[name=email]", "value": "tester@example.test"},
  {"fill": "input[name=password]", "value": "$RAPID_PASSWORD"},
  {"click": "button[type=submit]"},
  {"goto": "/orders/create"},
  {"fill": "input[name=name]", "value": "Rapid order"},
  {"click": "button[type=submit]"},
  {"expect_url": "/orders"},
  {"expect_text": "Rapid order"}
]}]}
```

Steps: `goto`, `fill`, `click`, `select`, `expect_url`, `expect_text`, `expect_no_text`. A failed step fails the flow and saves a screenshot. No flows file means Layer 3 is SKIP and the report says correctness is not proven. Projects that already use `@playwright/test` can keep those specs; run them too and quote their result.

## Desktop and mobile

Responsiveness is detected from a viewport meta tag, `max-width`/`min-width` media queries, or a mobile menu toggle. When responsive (or `--viewports all`), Layer 2 and Layer 3 rerun under Playwright device emulation for iPhone 13 and Pixel 5 (touch, mobile viewport). On mobile the lane opens the mobile menu before clicking, flags horizontal overflow, and warns on tap targets under 24 px. Results are reported per viewport.

- Ionic web builds (`ionic serve`) are normal web pages and are covered by these layers.
- Flutter and React Native native builds are not covered by Playwright. Pointer only: see the mobile guidance (integration_test / Patrol / Maestro).

## Official docs

- Playwright: https://playwright.dev/docs/intro and https://playwright.dev/python/docs/intro
- Locators: https://playwright.dev/docs/locators
- Emulation and devices: https://playwright.dev/docs/emulation
- API request context: https://playwright.dev/docs/api/class-apirequestcontext
- Screenshots: https://playwright.dev/docs/screenshots
- Playwright MCP (optional): https://playwright.dev/mcp/introduction
- Laravel routing: https://laravel.com/docs/13.x/routing
- Next.js route handlers: https://nextjs.org/docs/app/getting-started/route-handlers
