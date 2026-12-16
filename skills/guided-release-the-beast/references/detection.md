# Release the beast — intake detection

Run this at the start of every beast session, before the first edit. Record a short receipt. Own every guided family skill and pull each in at the right phase when detection says it applies.

## Family skills this mode owns

| Skill | When engaged |
|-------|----------------|
| `guided-buddy` | Teaching / coach / pair / Odin intent → hand off immediately |
| `guided-docs` | Missing or stale map; architecture health needs a map; unfamiliar slice |
| `guided-frontend` | UI surface or visual direction |
| `guided-plan` | Non-trivial feature, multi-file change, or explicit plan |
| `guided-tdd` | User asked test-first, or no tests exist around the change and TDD fits |
| `guided-coding` | Implementation / bug fix |
| `guided-refactoring` | Code-health findings in blast radius or blocking the change |
| `guided-review` | Always before closing verify |
| `guided-verify` | Always; includes rapid for web/mobile-web |
| `guided-infra` | Infra, deploy, or growth questions / signals |

## Detection checklist

Inspect the project and the ask. Fill each row.

### 1. Teaching intent
Phrases like teach me, coach me, let me type, pair, Odin → stop orchestration; hand off to `guided-buddy`.

### 2. Request type → playbook
feature | bug | refactor | UI | plan-only | infra | perf | investigate → `references/playbooks.md`.

### 3. Host capabilities
Can the host write files, run a shell, reach localhost/network? Blocked checks → `SKIP` with the host limit, never PASS. Codex may need `network_access` for rapid; dsh gates filesystem only.

### 4. Project memory
Load `AGENTS.md` (`## Guided`), else `docs/guided-memory.md`. Load `docs/repo-map.json` when present. Note freshness.

### 5. Language / framework / stack + versions
Detect stack (and versions when locked in manifests). Load matching rows from `guided-coding/references/quality-rules.md` and official-doc links. Prefer Documentation is Truth for the versions in use. Docs freshness: note stale docs if the lockfile is newer than memory.

### 6. UI surface
UI / layout / landing / dashboard → engage `guided-frontend`; record `ui.surface: existing | webapp | website | mobile`.

### 7. Mobile
Flutter, Ionic, Expo/React Native, SwiftUI, Jetpack Compose, KMP markers → mobile lane (`guided-coding/references/mobile.md`, `guided_run.py mobile`) and rapid approach for that stack (device or web+emulation).

### 8. Database
Migrations, schema.sql, Prisma, ORM models, or live DSN → run or schedule `guided_run.py db-audit`; load `guided-coding/references/database-design.md`. Legacy/maintained projects get safe expand-contract guidance, not a silent rewrite.

### 9. Tests
Find existing tests and runner. User asked TDD → `guided-tdd`. Missing/weak tests around the change → plan failing tests before fix (bug playbook) or TDD for new behavior.

### 10. Web app / site
Runnable HTTP UI → rapid testing with Playwright; desktop and mobile viewports when the app looks responsive. Start local/staging URL in the exit predicate.

### 11. Infra / growth (incl. Railway)

Docker, compose, edge, deploy, scale, growth watch, or Railway markers → engage `guided-infra`. Markers: `railway.json`, `railway.toml`, Railway env var names, Dockerfile/Procfile, deploy docs mentioning Railway.

When Railway (or similar PaaS) is detected, check:

- Build / start commands
- Health checks
- Env var completeness (names only — never print secret values)
- Migrations on deploy
- Worker / cron services
- Logging
- Restart policy
- Resource / cost waste (idle services, oversized instances)
- Security basics (no exposed DB proxy, secrets not committed)
- Staging vs production separation
- Backups

**Repo-side infra** (config files, Dockerfiles, deploy scripts, docs) may be edited and verified inside the loop.

**Live / costly / irreversible** (Railway dashboard changes, deploys, production changes, new paid resources, anything that raises cost, secret rotation, public DB proxy): prepare the exact change and recommendation, then pause for owner approval. Never deploy to production, never rotate secrets, never create a public database proxy.

Record infra findings in the detection receipt and final report. Broader in-repo improvements that help the task or clear a blocker are in scope; live platform mutations wait for approval.

### 12. Code health (blast radius)

Judge only what the task needs. Look for:

- Duplication and dead code
- Oversized files or functions
- Tangled responsibilities / weak module structure
- Layering or boundary violations
- Inconsistent patterns and poor naming
- Tight coupling
- Missing or weak tests around the change
- Database design smells in maintained projects (from db-audit)

**In blast radius or blocking the change:** engage `guided-refactoring` inside the loop (after green behavior or as required to make the change safe). Use `guided-docs` when the architecture map is missing or wrong for that slice.

**Outside task scope:** do not rewrite. List as recommendations in the final report.

### 13. Architecture improvement need

When layering, boundaries, or module structure must improve for this change to land cleanly, map with `guided-docs`, plan the minimal structural step, then refactor inside blast radius. Larger redesigns stay recommendations unless the human expands scope.

## Detection receipt (required)

Emit once after intake (and refresh if the task shifts):

```
DETECT:
request: <type>
playbook: <name>
teach: no|buddy
stack: <lang/framework@version or unknown>
ui.surface: none|existing|webapp|website|mobile
mobile: no|<stack>
database: no|yes (db-audit: planned|ran|skip)
tests: <runner or none>; tdd: yes|no
web.rapid: yes|no|n/a
infra: no|yes|railway
infra.repo_fixes: none|<short list>
infra.needs_approval: none|<short list of live/costly actions>
host: write=<y/n> shell=<y/n> network=<y/n|unknown>
memory: AGENTS|guided-memory|none; repo-map: yes|no
docs.freshness: ok|stale|unknown
code.health: clean|issues-in-radius|issues-out-of-scope
arch: ok|improve-in-radius|recommend-only
skills.engaged: <comma list of guided-* to pull in>
health.notes: <one line or none>
arch.notes: <one line or none>
infra.notes: <one line or none>
```

Include this receipt in the final report with which skills actually ran.
