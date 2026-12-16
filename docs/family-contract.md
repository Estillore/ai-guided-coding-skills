# Guided family contract

Shared rules for every guided skill. A skill is not done until this contract holds.

## Exclusive trigger

Load one skill. If two could match, use this order and stop:

1. Teach, coach, pair, manual mode, Odin mode → `guided-buddy`
2. Release the beast, `/release-the-beast`, session-wide full orchestration → `guided-release-the-beast`
3. Map a library or codebase, mental model, repo-map → `guided-docs`
4. Design, layout, visual direction, landing page, dashboard look → `guided-frontend`
5. Plan, architecture, decide structure, phases → `guided-plan`
6. Explicit test-first or coverage goal → `guided-tdd`
7. Implement, fix a bug, ship a change → `guided-coding`
8. Clean structure without new behavior → `guided-refactoring`
9. Review findings, security review → `guided-review`
10. Run checks, are we done, evidence → `guided-verify`
11. Infra or growth roadmap → `guided-infra`

`agents/guided-planner.json` and `agents/guided-reviewer.json` are agents, not skills.

## Design packs

Optional external design packs may still be installed in the app repo. `guided-frontend` owns the design decision inside the family. The Design lane in `guided-coding` remains for implementation-time adaptation when no prior design decision exists.

## Stop

Do not auto-chain. Recommend the next skill in one line, then stop.

### Session orchestrator exception

`guided-release-the-beast` is the session-wide exception. It owns every guided skill. While active it runs intake detection, then chains phases end to end (docs/map → plan → frontend when UI → coding or tdd → refactoring → review → verify including rapid testing, plus infra repo fixes when signaled) and does not stop between phases. Its exit condition is rapid testing `RAPID: PASS` with a receipt (or an explicit real-artifact substitute stated up front). `FAIL` and `SKIP` are not done. Live Railway/deploy/cost actions pause for approval. Phase skills invoked alone keep the no-auto-chain rule above. Teaching always yields to `guided-buddy`.

## Blast radius

Default 1–3 files. A larger set needs an explicit why before any edit.

## Evidence line

End every run with one line the host can check:

`EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP> (<one-line why>)`

SKIP is allowed only when the host cannot run the command. Say which host limit caused it.

## Quality principles (cite when they shape a decision)

- Sequence verifiable units — verify each small change before the next.
- Prefer real-artifact or harness evidence when available.
- Validate at system boundaries; keep internal logic pure.
- Attack a shared failed premise before a third variant fix (session orchestrator).
- Subtract dead weight before adding layers; test behavior, not implementation.
- Encode repeated lessons as lint, test, or harness structure.

When both a unit test and a harness or real-artifact check exist, prefer the latter in the evidence line.

## Memory

Update `AGENTS.md` in place. Replace the `## Guided` section. Do not create `docs/guided-memory.md` when `AGENTS.md` exists.

## File budget

OpenCode, Zed, Codex, and DeepSeek Harness (dsh) already load `AGENTS.md`. Update that file in place. Do not create `docs/guided-memory.md`, `docs/project-notes/`, or a new `docs/plans/<slug>.json` per pass.

Write at most:

- `AGENTS.md` — framework, entry, `php.call`, decisions, gotchas. Replace the `## Guided` section. Do not append a second one.
- `docs/plans/current.json` — only when validate-plan must run. Overwrite it. Delete nothing else.

The plan in chat is the deliverable. The JSON is the gate, not a document.

## Vanilla PHP

Page-script PHP uses `docs/vanilla-php.md`. Map the symptom include chain before editing. Do not treat a missing framework as permission to rewrite the app.
