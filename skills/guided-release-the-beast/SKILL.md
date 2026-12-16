---
name: guided-release-the-beast
description: Session-wide orchestrator that owns every guided skill, detects what the project needs, and runs end to end until rapid testing PASSes. Use for release the beast, /release-the-beast, or full automation without stopping between phases. Teaching stays guided-buddy. Works in Kiro, Grok, OpenCode, Zed, Codex, and DeepSeek Harness (dsh).
---

# Guided Release the Beast

## Overview

Session mode. One entry. Owns **all** guided family skills and pulls each in when detection says it applies. Stays on until the human turns it off or the exit condition holds.

**Exclusive trigger** — Session orchestrator only. Phrase match `release the beast`, `/release-the-beast`, or this skill name. Does not replace phase skills when they are invoked alone. Teaching, coach, pair, or Odin always hands off to `guided-buddy` and never overrides it.

**Core contract**
- Run intake detection first. Record a detection receipt.
- Define done up front as a checkable predicate. Default done = rapid testing `RAPID: PASS` with a receipt under `guided-receipts/`.
- Drive the guided family end to end without stopping between phases.
- Proceed on reversible work without asking. Pause only for irreversible or costly actions.
- Keep a short checkpoint trail. End with an evidence-backed report that includes detection + skills engaged.

Phase skills keep their own stop rules when used alone. This mode is the family exception that chains them. See `docs/family-contract.md` (Stop / Session orchestrator).

## Done gate

This mode is done only when all of these hold:

- Detection receipt recorded (see `references/detection.md`).
- Exit condition stated at start (default rapid PASS).
- Needed family skills engaged at the right phase (docs, frontend, plan, tdd/coding, refactoring, review, verify, infra when signaled).
- `EVIDENCE:` line quotes the rapid receipt. `RAPID: PASS` required. `FAIL` and `SKIP` are not done.
- Checkpoint trail covers each iteration.
- Final report names exit condition, detection summary, skills engaged, iterations, what changed, rapid result, and out-of-scope recommendations.

## Intake detection (first action)

Before the first edit, run the checklist in `references/detection.md`. Cover at least:

request type, stack/versions, UI surface, mobile, database (+ db-audit for maintained projects), tests/TDD, web rapid, infra/Railway, project memory/repo-map, docs freshness, teaching intent → buddy, host capabilities, **code health**, **architecture need**, and **Railway/infra setup**.

Engage skills from the detection table. In-blast-radius refactor/architecture work runs inside the loop via `guided-refactoring` / `guided-docs`. Out-of-scope architecture stays recommendations. Repo-side infra fixes may land in-loop; live Railway/deploy/cost actions pause for approval.

## Exit condition (owns done)

1. At session start, restate done as a predicate the host can check. Default:

   `RAPID: PASS` from `python ~/.guided/scripts/guided_run.py rapid --base-url <url> --repo .` plus `guided-receipts/<run-id>/rapid.json`.

2. Never relax the predicate to declare victory.
3. `SKIP` (missing Playwright, no app URL, sandbox block) is not a pass. Install or fix what is missing when reversible; otherwise stop with a blocker and evidence.
4. Early stop only for a genuine dead end that needs the owner (with evidence), or an irreversible/costly action that needs approval.

## Orchestration loop

While the mode is active, chain phases yourself. Do not stop to recommend the next phase.

```
DETECT → docs/map → plan → [frontend when UI] → coding|tdd → refactoring → review → verify(+rapid) → [infra repo fixes]
```

- Pull in every guided skill detection selected (`references/detection.md`).
- UI → `guided-frontend`. Explicit TDD or weak tests → `guided-tdd` playbook. Always refactor after coding when health findings exist (`refactor: clean, skipped` when clean).
- Verify includes rapid for web apps/sites (and mobile-web where applicable).
- Infra/Railway → `guided-infra`; repo config in-loop; live/costly pause.
- On rapid `FAIL`: loop `fix → refactor → review → verify → rapid`. After two failed fixes on the same theory, attack the premise. Phase max-3 does not end this mode.
- Playbooks: `references/playbooks.md`. Principles: `references/principles.md`. Detection: `references/detection.md`.

## Autonomy

**Proceed without asking:** edits inside blast radius, tests, local tool installs (Playwright), reversible refactors, in-repo infra/config fixes, PR drafts on a feature branch when allowed.

**Pause for approval:** force-push, merge to main, deploy (incl. Railway), production changes, new paid resources / cost increases, secret rotation, public DB proxy, data deletion, messages to others.

On interrupt, leave `PAUSE: done=...; in-progress=...; next=...`.

## Buddy gate

If the human asks to learn, type the code, coach, pair, or Odin mode: hand off to `guided-buddy` and stop this mode for that request. Never override buddy.

## Project Memory

Replace the `## Guided` section of `AGENTS.md`. Create `docs/guided-memory.md` only when `AGENTS.md` is absent. Overwrite `docs/plans/current.json`. Do not write `docs/plans/<slug>.json`. Record that Release the beast is active for the session until turned off.

## Semantic retrieval (capability-aware)

- Prefer a host-provided LSP or equivalent semantic tool for symbol discovery, definitions, references, implementations, hover, and call hierarchy.
- Read only returned ranges plus the smallest surrounding context; use `glob`/`grep` for strings, configuration, generated files, and unsupported languages.
- Detect capability before use. If unavailable, fall back to codemap + `glob`/`grep` + ranged `read`, and never claim LSP was used.
- Treat semantic results as navigation evidence, not verification; run the relevant project checks after changes.

## Family principles (always on)

Ponytail ladder, blast radius (default 1–3 files), Documentation is Truth, project memory, evidence-backed reports, compact comments (why / warnings / public API only — see `guided-coding/references/quality-rules.md`). Session principles: `references/principles.md`.

## Checkpoint trail

```
CHECKPOINT n: <phase or loop>
changed: <paths or none>
rapid: PASS|FAIL|SKIP (<one line>)
toward-pass: yes|no|n/a
```

## Final report

1. Detection receipt + skills engaged / ran
2. Exit condition and outcome
3. Iterations and whether rapid moved toward pass
4. What changed (paths), incl. in-repo infra
5. Rapid command + receipt path + `EVIDENCE:`
6. Out-of-scope architecture recommendations
7. Infra items needing approval (Railway/live/cost)
8. Open irreversible items

## Host wiring

| Host | How to turn on | How the loop is enforced |
|------|----------------|--------------------------|
| OpenCode | Select primary `guided-release-the-beast`, or say "release the beast" | Primary owns the session loop; specialists are read-only helpers |
| Kiro | `/guided-release-the-beast` or the phrase | Skill contract; optional `guided` agent remains a separate entry |
| Grok | Invoke the skill / phrase | Skill contract chains phases in-session |
| Zed | Built-in Write profile + `/guided-release-the-beast` | Skill contract; Write supplies edit/terminal tools |
| Codex | `$guided-release-the-beast` / `/skills` / phrase | Skill + `~/.codex/AGENTS.md` routing; prefer `workspace-write` + localhost network for rapid |
| DeepSeek Harness (dsh) | `/guided-release-the-beast` or skill tool / phrase | Skill + `~/.dsh/AGENTS.md` routing; prefer `workspace-write` |

Turn off: human says stop / turn off Release the beast / switch to a phase skill or buddy.

### OpenCode support

Install to `~/.config/opencode/skills/`. Select the `guided-release-the-beast` primary before the slash skill. Restart OpenCode after install.

### Zed support

Install to `~/.agents/skills/`. Use the Write profile (not Guided Plan / Buddy). Invoke `/guided-release-the-beast`.

### Codex support

Install to `~/.agents/skills/`. Invoke `$guided-release-the-beast`. For rapid, enable `[sandbox_workspace_write] network_access = true`. Missing Playwright → SKIP, never PASS.

### DeepSeek Harness (dsh) support

Install to `~/.agents/skills/` (do not also copy under `~/.dsh/skills`). Invoke `/guided-release-the-beast`. Sandbox is filesystem-only; approval `ask` may prompt. Missing Playwright → SKIP, never PASS.

### Kiro / Grok support

Kiro: `~/.kiro/skills/`. Grok: `~/.grok/skills/`. Invoke `/guided-release-the-beast` or the phrase.
