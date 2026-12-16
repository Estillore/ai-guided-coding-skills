---
name: guided-infra
description: Infrastructure and growth roadmap only. Use when the change touches containers, edge, data stores, or a growth signal already crossed. Emits Now/Next/Later and stops. Not a default loop step. Works in Kiro, Grok, OpenCode, Zed, Codex, and DeepSeek Harness (dsh).
---

# Guided Infra

## Overview

Turn “the app is growing” into a clear, evidence-backed plan for what to change next — before scale, reliability, or security becomes an emergency.

**Core contract**
- AI audits what the codebase **has** (harness facts + code reading) against what it **should have** (official-doc standards for each detected area), maps the current architecture and infrastructure to the next rung(s), and produces a staged **Now / Next / Later** roadmap.
- Every recommendation cites the observed signal + the doc-backed criterion — **when to use this vs that** (queue vs cron, cache vs replica, object storage vs local disk, edge vs origin, managed vs self-hosted) — with a link to the current official documentation.
- **AI recommends; the human approves.** Infra changes are sensitive mutations — never applied silently. Approved items go to `guided-coding` (or `guided-plan` first when large).
- The harness does the deterministic detection; this skill is the judgment layer.

This skill is the growth and evolution advisor of the guided family. It never blocks the loop.


## Done gate

Follow `docs/family-contract.md`. This skill is done only when all of these hold:

- The exclusive trigger matched this skill, not a neighbor.
- Blast radius was declared before any edit.
- The evidence line is present: `EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP> (<why>)`.
- The next skill is named in one line, then stop. Do not auto-chain.


## Connected workflow & hand-offs

| Human situation | Recommend |
|-----------------|-----------|
| “The app is growing — what should we update?” | Stay here (`guided-infra`) |
| “Is this ready to scale / for production?” | Stay here, run the growth audit |
| “Roadmap item approved — implement it” | → `guided-coding` (small) or → `guided-plan` → `guided-coding` (large) |
| “Plan a migration (DB, host, service split)” | → `guided-plan` with the roadmap item as the goal |
| “Infra change introduced a quality/security risk” | → `guided-review` |
| “Confirm the infra change actually works” | → `guided-verify` |
| “Document the current infrastructure reality” | → `guided-docs` (repo-map) |
| “Ship in-repo infra fixes and keep going until rapid passes” | → `guided-release-the-beast` |

**Where it fires in the loop**
```
guided-review → guided-verify ── growth watch ──→ guided-infra (roadmap)
                     └────→ guided-plan pulls relevant items when a task touches infra
```

## Project Memory (self-regenerative)

Load project memory first (`AGENTS.md`, `.grok/project-memory.md`, `.kiro/project-memory.md`, `CLAUDE.md`), plus `docs/repo-map.json` when present. The repo-map's `infrastructure` block is the last known infra snapshot and `growth.last_audit` / `growth.recommended` drive the automatic-trigger cooldown. The harness `growth` command refreshes both when run. After an audit, record only what matters: accepted roadmap items, deferred decisions, and the next re-check trigger. Replace the `## Guided` section of `AGENTS.md`. Create `docs/guided-memory.md` only when `AGENTS.md` is absent. Overwrite `docs/plans/current.json`. Do not write `docs/plans/<slug>.json`.

## Kiro IDE support

Works in every Kiro environment. Install to `~/.kiro/skills/` or `.kiro/skills/`. Type `/` to invoke.

| Kiro workflow | How to use this skill |
|---------------|-----------------------|
| **Spec** | When the spec's scope triggers infra work (new service, queue, storage) |
| **Quick Spec** | Same — sanity-check the growth impact before closing |
| **Plan** | Feed roadmap items into the plan when the task touches infra |
| **Bug Fix** (Debug) | When the bug's root cause is operational (no healthcheck, no limits, drift) |
| **Default** | Any time the human asks “is this ready to scale?” |

## OpenCode support

Works natively in OpenCode via the Agent Skills standard. Install to `~/.config/opencode/skills/` (global) or `.opencode/skills/` (project); also under `.claude/skills/`. Follow the memory contract in Project Memory.

## Zed support

Works natively with the Zed Agent. Install to `~/.agents/skills/` (global) or `.agents/skills/` (project). Invoke with `/guided-infra` or `@guided-infra`. Follow the memory contract in Project Memory.

## Codex support

Works with OpenAI Codex (CLI, IDE extension, cloud agent). Install to `~/.agents/skills/` (global) or `.agents/skills/` (project). Invoke with `$guided-infra` or `/skills`. Follow the memory contract in Project Memory.


## DeepSeek Harness (dsh) support

Works with DeepSeek Harness (`dsh`). Install to `~/.agents/skills/` (global) or `.agents/skills/` / `.dsh/skills/` (project). Invoke with `/guided-infra` or the `skill` tool. Follow the memory contract in Project Memory.

## Core Rules

1. **Evidence first.** Every roadmap item cites a signal — a harness gap/fact, a read code fact, or a memory fact. No signal → it does not belong in Now (Ponytail guard).
2. **Next rung only.** Recommend the next 1–2 rungs on the ladder, matched to the codebase's actual state. Enterprise patterns only when signals demand them (real traffic, data volume, team size, deploy constraints).
3. **Official docs are the source.** Fetch current docs for the detected stack (whatever it runs — containers, edge/CDN, DB, cache, queue, storage, auth) at recommendation time and cite the link. Never rely on stale training data for versions or product names.
4. **Standards check, doc-backed.** For each area the codebase touches, research the official when-to-use guidance and measure the codebase against it. No doc-backed criterion → no recommendation; the ladder never prescribes tools the stack doesn't need.
5. **Recommend, never apply.** Infra changes are sensitive. Present the roadmap, get explicit approval, then hand off. Security-sensitive items also get the security lens.
6. **Terse senior voice.** Short items, concrete files, effort/risk, doc link.

## Growth audit workflow

1. **Load memory** — repo-map `infrastructure` + `growth`; project conventions.
2. **Run the harness** — `python ~/.guided/scripts/guided_run.py growth --repo <dir>` produces facts (stack, layers, bands), gaps, a receipt, and refreshes memory. Advisory only.
3. **Read what the facts reference** — the PaaS config (`railway.json`/`railway.toml`, `nixpacks.toml`, `fly.toml`, `render.yaml`), the compose file, Dockerfile, queue/cache config, migration layout, API layer. Map, do not guess.
4. **Research when-to-use per area** — for each detected area (hosting/PaaS, CI/CD, containers, edge/CDN, DB, cache, queue, storage, auth, observability, cost), fetch the official docs' when-to-use guidance and record the criterion you will apply (when a queue beats cron, when a cache beats a replica, when object storage beats local disk, when edge protection pays off).
5. **Map the rung** — current architecture + infra state → next rungs (ladders below; full detail in `references/evolution-ladders.md`).
6. **Produce the roadmap** — Now / Next / Later; each item: signal, pattern/technique, why now, effort/risk, doc link. Keep it 3–7 focused items.
7. **Close** — recommend hand-offs; write accepted/deferred decisions to memory.

## Architecture evolution ladder (summary)

| You are here (signal) | Next technique |
|-----------------------|----------------|
| Controllers do business + data access | **Service layer** — extract business logic out of controllers |
| Controller → service, DB access inline | **Repository layer** — isolate persistence behind interfaces |
| Controller → service → repository | **DTOs at boundaries** — stop leaking entities across the API edge |
| DTOs added, rules still framework-bound | **Domain layer (framework-free)** — ports & adapters / hexagonal |
| Fat multi-purpose services | **Actions / Use cases** — one operation per class |
| Domains multiplying, coupling across them | **Modular monolith** — bounded contexts with enforced boundaries |
| Writes followed by events (dual-write risk) | **Transactional outbox + queue workers** |
| Read-heavy endpoints hammering the same DB | **Cache layer / read models** |
| Real team + deploy pressure (not before) | **Strangler fig toward services** — last resort, signals required |
| Second app duplicating users/login | **Central identity provider (SSO)** — custom domain + OAuth2/OIDC (e.g., Laravel Passport); department apps are clients; company portal role sees all. Guard: never for a single app |

## Infrastructure evolution ladder (summary)

| You are here (signal) | Next step |
|-----------------------|-----------|
| App runs manually anywhere | **Containerize** — Dockerfile + compose (app + db); or start on a **managed PaaS** (Railway, Fly, Render, Cloud Run) |
| On a managed PaaS, defaults everywhere | **PaaS baseline** — private networking for DB/Redis/workers, only the web service public, healthcheck path, replicas/sleep, platform volumes + backups |
| Single compose, defaults everywhere | **Reliability baseline** — healthchecks, restart policies, resource limits, non-root, multi-stage |
| Secrets in files / compose | **Secret hygiene** — untrack `.env`, use a secret manager |
| DB with no restore path | **Backups + tested restore** |
| No insight when production misbehaves | **Observability** — structured logs, error tracking, metrics, health endpoint |
| Failures found by users, nobody notified | **Alerting** — health endpoint + uptime monitor + notify |
| Deploys go straight to prod | **CI/CD + deploy safety** — tests on every push, staging before prod, rollback path, DB snapshot before prod migrations |
| Public origin directly exposed | **Edge / Cloudflare** — CDN + WAF + TLS in front; R2 for assets; Workers for edge logic |
| Slow request-bound work | **Async** — queue workers + scheduler as separate services |
| Data growing, queries slowing | **Data scale** — indexes, pooling, replicas/read models, archival |
| Uptime and team demand it | **Orchestration/HA** — stay on the managed platform with replicas; k8s only with real signals |
| Bill rising, idle services, no caps | **Cost watch** — usage/spend signals, idle services, serverless sleep, usage limits/resource caps; recommend freezing idle services, never apply |
| Schema changes with downtime | **Expand–contract migrations** — zero-downtime pattern |

A managed PaaS (Railway, Fly, Render, Cloud Run) is a valid **starting point**, not only a late rung — audit it against the PaaS baseline, not against a self-run compose.

**Don't skip rungs.** No Kubernetes for a 2-service compose or a tiny PaaS app. No microservices without a team that deploys independently.

## Roadmap output format

```markdown
## Growth audit — <date> (sha <short>)

Current: 2-service compose (app + db), MySQL 8, no CI/CD, no observability
Signals: 612 source files (growing), 42 migrations, app service missing healthcheck,
         layered controller-service-repository detected (no DTO/domain layer yet)

### Now (do with the next change)
1. **Docker reliability baseline** — add `healthcheck` + `restart: unless-stopped` to `app`.
   Signal: `compose.app.no-healthcheck`, `compose.app.no-restart`. Effort S. Docs: <link>.
2. **Untrack `.env` + rotate the exposed password** — `DB_PASSWORD` literal in compose.
   Signal: `compose.hardcoded-secret.password`. Effort S. Risk: high if shipped.

### Next (when <signal>)
1. **Extract repositories layer** — controllers currently query directly...
2. **Backups + restore test** — no backup asset found with MySQL present...

### Later (revisit when <signal>)
1. **Cloudflare edge in front** — when traffic/WAF need appears (currently direct ports).
2. **Transactional outbox** — when the first write+event flow lands.

Deferred decisions: retry after growing; no k8s until X.
```

## Automatic trigger (growth watch)

- **From guided-verify:** when the change touched infra files (Dockerfile, compose, wrangler, migrations, queue/cron config) or growth thresholds crossed, verify runs the harness `growth` command and appends a 3-line growth watch pointing here.
- **Cooldown:** automatic runs skip when `growth.last_audit` is under 14 days old (explicit asks always run).
- **Explicit:** “is this ready to scale?”, “what should we update?”, “growth audit” run immediately.

## Anti-patterns

- Recommending Kubernetes, microservices, or a rewrite for a small app.
- Dumping 20 items — the roadmap is 3–7 focused items, staged.
- Applying infra changes without explicit approval.
- Stale advice (old product names, old versions) instead of current docs.
- Recommending tools the team cannot operate — ops burden is a cost.
- Ignoring the project's existing conventions in favor of a personal favorite stack.
- Applying a fixed Docker/Cloudflare playbook to a stack that runs neither — the audit follows the codebase's actual areas.
- Recommending a tool without its doc-backed when-to-use criterion.

## Resources

- `references/evolution-ladders.md` — full ladders with signals, patterns, and what not to skip.
- Harness receipt — `guided-receipts/<run>/growth.json` (facts, gaps, recommendation).
- Reuse Ponytail and quality rules from guided-coding (`../guided-coding/references/quality-rules.md`); hand implementations to guided-coding / guided-plan.
