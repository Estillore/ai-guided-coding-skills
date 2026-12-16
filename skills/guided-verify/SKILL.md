---
name: guided-verify
description: Close the loop with evidence. Use for verify, run the checks, are we done, or confirm this works. Runs the planned checks, auto-fixes up to 3 loops, reprints blast-radius drift. Design review belongs to guided-review. Works in Kiro, Grok, OpenCode, Zed, Codex, and DeepSeek Harness (dsh).
---

# Guided Verify

## Overview

Turn “it looks done” into “we have evidence it works.”

**Core contract**
- AI runs the exact verification commands, auto-applies the minimal fix for any failure, and re-runs until green (max 3 fix loops).
- AI edits the codebase directly when fixes are needed.
- AI reports commands run + results as evidence at the end.

This is the final gate of the guided family.


## Done gate

Follow `docs/family-contract.md`. This skill is done only when all of these hold:

- The exclusive trigger matched this skill, not a neighbor.
- Blast radius was declared before any edit.
- The evidence line is present: `EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP> (<why>)`.
- The next skill is named in one line, then stop. Do not auto-chain.


## Project Memory (self-regenerative)

Load `docs/guided-memory.md` and `docs/repo-map.json` when present. Prefer recorded test commands over guessing. Replace the `## Guided` section of `AGENTS.md`. Create `docs/guided-memory.md` only when `AGENTS.md` is absent. Overwrite `docs/plans/current.json`. Do not write `docs/plans/<slug>.json`. Do not append a project-memory section to `AGENTS.md`.

## Semantic retrieval (capability-aware)

- Prefer a host-provided LSP or equivalent semantic tool for symbol discovery, definitions, references, implementations, hover, and call hierarchy.
- Read only returned ranges plus the smallest surrounding context; use `glob`/`grep` for strings, configuration, generated files, and unsupported languages.
- Detect capability before use. If unavailable, fall back to codemap + `glob`/`grep` + ranged `read`, and never claim LSP was used.
- Treat semantic results as navigation evidence, not verification; run the relevant project checks after changes.

## Kiro IDE support

Works in every Kiro environment. Install to `~/.kiro/skills/` or `.kiro/skills/`. Type `/` to invoke.

**Pairing with Kiro built-in workflows**

| Kiro workflow | How to use this skill |
|---------------|-----------------------|
| **Spec** | Final gate before closing the spec — run the real checks |
| **Quick Spec** | Same — confirm the lighter workflow actually works |
| **Plan** | After the plan has been implemented, close the loop with evidence |
| **Bug Fix** (Debug) | After the fix is written, confirm the failure is gone and nothing else broke |
| **Default** | Any time the human asks “are we actually done?” |

## OpenCode support

Works natively in OpenCode via the Agent Skills standard. Install to `~/.config/opencode/skills/` (global) or `.opencode/skills/` (project); also under `.claude/skills/`.

**Pairing with OpenCode agents**

| OpenCode agent | How to use this skill |
|----------------|-----------------------|
| **Plan** | Safe for listing and interpreting verification results (read-only). |
| **Build** | Use when fixes are needed; AI applies them and re-runs. |

Run the checks. Record new verification commands with the memory contract above so future sessions stay accurate.

## Zed support

Works natively with the Zed Agent. Install to `~/.agents/skills/` (global) or `.agents/skills/` (project). Invoke with `/guided-verify` or `@guided-verify`. Follow the memory contract in Project Memory.

## Codex support

Works with OpenAI Codex (CLI, IDE extension, cloud agent). Install to `~/.agents/skills/` (global) or `.agents/skills/` (project). Invoke with `$guided-verify` or `/skills`. Codex can run the planned checks inside the sandbox; prefer `workspace-write` so auto-fixes can land. For the rapid lane, also set `[sandbox_workspace_write] network_access = true` (or an equivalent localhost allow) so endpoint sweeps and Playwright can reach the running app; missing Playwright still reports SKIP, never PASS. Follow the memory contract in Project Memory. See `references/rapid-testing.md`.


## DeepSeek Harness (dsh) support

Works with DeepSeek Harness (`dsh`). Install to `~/.agents/skills/` (global) or `.agents/skills/` / `.dsh/skills/` (project). Invoke with `/guided-verify` or the `skill` tool. Prefer `workspace-write` so auto-fixes can land. The dsh sandbox gates filesystem only (not network), so rapid localhost/staging probes do not need a Codex-style `network_access` flag; approval `ask` may still prompt. Missing Playwright still reports SKIP, never PASS. Follow the memory contract in Project Memory. See `references/rapid-testing.md`.

## Core Rules

1. **AI runs checks + auto-fixes; reports evidence. This rule is absolute.**
   - Edit the codebase directly when a fix is needed.
   - Run commands with the execution tool; never ask the human to run them.
   - On failure: diagnose, apply the minimal fix, re-run only the failed check (max 3 loops, then report blocker).

2. **Evidence over opinion.** Prefer commands the project already uses (package.json scripts, make targets, existing CI, etc.).

3. **Ponytail on fixes.** Smallest change that makes the check green.

4. **Terse senior voice.**

## Vanilla PHP checks

On vanilla PHP, do not demand PHPStan above level 0 or Oxlint on inline script tags. Those are later rungs in `guided-refactoring`, not review failures.


When `framework.name` is `vanilla-php`, the required evidence is `php -l` on each file in `php.symptom_chain` plus the recorded `php.repro`. A missing PHPUnit suite is not a failure. Do not invent a framework build step.

## What to verify (default checklist)

Run only what is relevant to the change. Typical order:

1. **Type / compile check** (tsc, mypy, etc.)
2. **Unit / integration tests** that cover the changed behavior
3. **Lint** (if the project has a fast one)
4. **Build** (if relevant)
5. **Critical path / e2e** (only when the change is user-facing or cross-cutting)
6. **Light security sanity** (secrets, obvious injection, auth gaps) — deeper security stays in guided-review
7. **React audit (React projects only)** — `python ~/.guided/scripts/guided_run.py react-doctor --repo <dir> --scope changed --blocking error` (pinned binary auto-downloads on first use; SKIP when not React/offline → note in one line and continue). FAIL routes back to `guided-coding` like any red check; stale-green rule applies.
8. **Growth watch (infra touched)** — when the change touched infra files (Dockerfile, compose, wrangler, migrations, queue/cron config), run `python ~/.guided/scripts/guided_run.py growth --repo <dir>`. If it recommends an audit, append 3 lines (top gaps + recommendation) and point to `guided-infra`. Cooldown: automatic runs skip when `growth.last_audit` in the repo-map is under 14 days old (explicit asks always run).
9. **PHP audit (PHP projects only)** — `python ~/.guided/scripts/guided_run.py php-audit --repo <dir> --scope changed --blocking error` (runs only auditors the project already has; never installs; SKIP when not PHP / no php / no tools → note in one line and continue). FAIL routes back to `guided-coding` like any red check; stale-green rule applies.
10. **JS lint (projects with .js/.mjs/.cjs assets)** — `python ~/.guided/scripts/guided_run.py js-lint --repo <dir> --scope changed --blocking error` (oxlint: project's own binary if present, else the pinned npx download; never installs into the project; never runs `--fix`; SKIP when no JS / no Node / offline / the repo ships an evaluable oxlint config → note in one line and continue). FAIL routes back to `guided-coding`. Read the `inline_js_coverage` field in the receipt: inline `<script>` bodies inside `.php` templates are invisible to oxlint, so a green run is only as complete as the externalisation rate. A `SKIP` from the `ensure` step means the scan did not run — never report that as a clean result. The lane writes a starter `.oxlintrc.json` when the project has none (never overwrites an existing config; `--no-init-config` opts out) — if a `[WRITE] config` line appears, say so and tell the human to commit it so CI matches. To sweep every project on the machine without naming them, use `js-lint --discover` (preview, writes nothing) then `js-lint --all`. Also check the `config` step — without `env.browser`, the default-on `no-undef` rule cannot see `document`/`window` and every finding is a false positive.

11. **Rapid test lane (web apps and websites)** — when the human asks for rapid testing, a browser test, "test everything", "every button", or "every endpoint", or when a user-facing change is ready to close: run `python ~/.guided/scripts/guided_run.py rapid --base-url <local-or-staging-url> --repo <dir>` against the running app. Three layers: (1) endpoint sweep without a browser, (2) headless Playwright crawl, click-through and full form exercise on desktop and, when responsive, iPhone and Pixel emulation, (3) written critical-flow specs in `docs/rapid-flows.json`. Layers 1-2 prove nothing is broken; only Layer 3 proves correctness. Local or staging with test data only, never production; form submits need `--allow-writes`. Report the feature inventory and per-form results. Details: `references/rapid-testing.md`.

Framework-aware checks (Django, Laravel, Next.js, etc.) activate automatically when the project type is clear from memory or files.

**Mobile projects** — run `python ~/.guided/scripts/guided_run.py mobile --repo <dir>` and cover the device checks in `../guided-coding/references/mobile.md` (offline, permissions, back navigation, safe areas, orientation, accessibility). SKIP when the toolchain is missing; never report SKIP as PASS.

## Accuracy gates (prove the tests themselves)

Green suites can lie. Run the gate that matches the change; thresholds come from the Plan IR `accuracy` block (defaults below):

1. **Mutation gate (test-the-tests)** — scoped to touched business logic only, never the whole repo.
   - PHP: `vendor/bin/infection --filter=<touched files> --min-msi=<n> --threads=4` (default min 70 MSI on covered code).
   - React/TS: `npx stryker run` with `coverageAnalysis: perTest`, `mutate` limited to touched files, `break` threshold from plan (default 50, raise toward 75).
   - Each survived mutant → write the missing test, re-run. Use incremental mode in CI.
2. **Contract gate (the seam)** — when request/response shape changed or a consumer reads new fields.
   - Full: Pact consumer test (React, `PactV4` + `MatchersV3`) + provider `Verifier` replay against real PHP; `can-i-deploy` before release. Nullable fields need explicit `nullValue()` matchers.
   - Light (same repo, one consumer): backend asserts exact JSON shape + frontend fixture mirrors it; one contract test compares fixture vs live response.
3. **Architecture gate (shape, not behavior)** — when layers, dependencies, or conventions are touched.
   - PHP: `vendor/bin/deptrac analyse` (controllers→services→repositories, domain framework-free, no cycles). Baseline legacy debt with `skip_violations`, never new ones.
   - PHP alt: Pest `arch()` tests. React/TS: `dependency-cruiser` boundaries.
4. **Flake rule** — a test that passes 9/10 proves nothing. Fresh DB per test (transactions), seeded data, frozen time, no real network, no order dependence. Retry once to detect flakes; a flaky test FAILS the gate until fixed or quarantined with a tracked follow-up.

**Harness as the Heart + package-scoped verification**
When the change involves an agent, multi-step tool use, large/monorepo code, or Harness plugins:
- Prefer package-scoped or targeted test commands over full-suite runs.
- Optionally use official DeepSeek Harness commands or Minimal mode for verification.
- Same automation contract: AI runs the commands and applies fixes directly.

## Workflow

1. **Load context + deterministic gates**
   Memory + what just changed (diff, file list, or recent edits).
   - If a Plan IR exists: run `python ~/.guided/scripts/guided_run.py validate-plan <plan.json> --changed <touched files>` (or `verify --plan` to run the full harness). A FAIL (or blast-radius drift) blocks the green declaration — route back to `guided-coding` first.
   - Confirm touched files ⊆ planned blast radius; flag drift as a finding.

2. **Run the verification plan (prefer the harness)**
   `python ~/.guided/scripts/guided_run.py verify --repo <dir> [--plan <plan.json>]` runs the ladder + planned accuracy gates and writes a JSON receipt (exit 0 = PASS).
   Run the relevant commands in order, capturing output for each (harness does this; manual runs must match it).
   - React projects: run the react-doctor gate (checklist item 7) alongside the ladder — its FAIL routes back to guided-coding.
   - PHP projects: run the php-audit gate (checklist item 9) alongside the ladder — its FAIL routes back to guided-coding. Registered PHP MCPs (`phpstan_analyze`, `phpcs_check`, Boost tools) may assist exploration mid-verify, but only harness receipts count as evidence.
   - Projects with JS assets (including vanilla-PHP pages with externalized scripts): run the js-lint gate (checklist item 10) alongside the ladder — its FAIL routes back to guided-coding. Quote the `inline_js_coverage` number in the close report when it is non-zero.
   - Infra touched: run the growth watch (checklist item 8) and include its recommendation in the close report.

3. **On failure (error-count rule)**
   - Diagnose the failure (build-error-resolver style).
   - Apply the complete minimal fix directly.
   - Re-run only the failed check.
   - Track the error count: keep fixing while it reaches a new minimum (max 3 loops). If two consecutive rounds do not reduce it, stop and report the blocker truthfully — never disguise it.
   - Stale-green rule: any edit invalidates all prior green outputs. Never report an old PASS as current evidence; re-run after every fix. A non-zero exit is never success.

4. **Close**
   When the relevant checks are green, report the short Done checklist with evidence.

   For high-risk or production-facing changes, the evidence may include one optional line if relevant:
   - Security boundary checked (input validation / no secrets / parameterized query)
   - Observability note (log or error path) when the project already instruments
   - Rollback or flag note


    ```
    Done?
    - [x] Relevant tests / checks are green (outputs below)
    - [x] Database invariants hold (if any)
    - [x] Events use Transactional Outbox (if any)
    - [x] Changes applied + verified by AI
    ```

   Then stop. Do not invent extra work.

## CI/CD pipelines (when asked)

When the human asks for a CI/CD pipeline, GitHub Actions, or “what should run on push/PR”:

1. Load the reference: `references/ecc-ci-cd.md`
2. Detect the project's real package manager, test scripts, and language from project memory / codebase.
3. Create the **smallest complete pipeline** that matches the project (usually the test job first) by writing `.github/workflows/ci.yml` directly.
4. Run available local validation (or `actionlint` if present) and fix until green.

## Output format (three separated claims — never conflate)

Pin the revision first: `git rev-parse --short HEAD` (or state `uncommitted` when nothing is committed).

```markdown
## Verify — <short-sha or uncommitted>

1. Checks (tool output only):
   - `npm test -- createOrder` → PASS (12 passed)
   - `npx tsc --noEmit` → clean
   - `npm run lint` → clean
   - `react-doctor (changed)` → clean / N errors (React only)
   - `php-audit (changed)` → clean / N errors + M warnings (PHP only)
   - `js-lint (changed)` → clean / N errors + M warnings; inline JS in .php: N blocks not covered

2. Review (static findings): none / [fixed CRITICAL file:line …]

3. Manual (needs a human): <only if perceptual/manual review is required, else `n/a`>

Done?
- [x] Relevant tests / checks are green (outputs above, current revision)
- [x] Database invariants hold (if any)
- [x] Events use Transactional Outbox (if any)
- [x] Changes applied + verified by AI
```

On failure:

```markdown
## Failure → Fixed

Command: `npm test -- createOrder`
Problem: …
Fix applied in `src/orders/cancelOrder.ts:34-41`:
```ts
// exact code applied
```
Re-ran: PASS.
```

## Anti-patterns

- Asking the human to run checks or type fixes.
- Continuing to add “nice-to-have” tests after the definition of done is met.
- Long theoretical discussions about testing strategy.
- Deep security audits (point the human to guided-review instead).

## Connected workflow & hand-offs

This skill is the final gate of the guided family. Actively recommend the right previous skill when verification reveals issues:

| Human situation | Recommend |
|-----------------|-----------|
| “Tests fail because of missing understanding” | → `guided-docs` |
| “Failures need a short plan” | → `guided-plan` |
| “Failures need new implementation” | → `guided-coding` |
| “Failures are structural / messy code” | → `guided-refactoring` |
| “Failures are quality or security issues” | → `guided-review` |
| “Infra/scaling growth needs a roadmap” | → `guided-infra` |
| “Keep going until rapid testing passes” | → `guided-release-the-beast` |
| All relevant checks green | → Stop. Loop is closed. |

**Typical happy path (automation loop)**
```
guided-docs → guided-plan → guided-coding → guided-refactoring → guided-review → guided-verify
```

**Cleaning path**
```
guided-docs → guided-refactoring → guided-verify
```

## Resources

- Reuse Ponytail and quality rules from guided-coding (`../guided-coding/references/quality-rules.md`).
- When migrations or schema files changed, run `python ~/.guided/scripts/guided_run.py db-audit --repo <dir>` and report new possible smells against `../guided-coding/references/database-design.md` in the evidence.
- Project memory should eventually record the project’s real test and CI commands so verification stays fast and accurate.
