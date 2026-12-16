# AGENTS.md

## Guided

- Framework: python-stdlib 3.x. Source of standards: project convention (`docs/family-contract.md`).
- Structure: flat toolkit. `skills/` is copied verbatim by the installers. `scripts/guided_run.py` is the stdlib harness.
- Plan file: overwrite `docs/plans/current.json` only. Do not write `docs/plans/<slug>.json`.
- Memory: replace this `## Guided` section. Create `docs/guided-memory.md` only when `AGENTS.md` is absent.
- Contract: the eight memory skills and README use that paragraph. The OpenCode planner edit allow is `*`, `docs/plans/current.json`, `AGENTS.md`, and `docs/guided-memory.md`.
- Gotcha: a non-empty Plan IR `accuracy` array makes `guided_run` demand Infection, Pact, or Deptrac. Prose slices leave those arrays empty.
- Decision 2026-10-13: optional external design packs stay out of `skills/`. Install them in the frontend repo. One skill per UI pass. `guided-frontend` owns the in-family design decision. Detect the surface first: an existing pattern wins; a web app stays minimal and readable; a website gets entrance fades and scroll motion. OpenCode's skill root is an ECC junction, so do not `npx skills add` there.
- Design lane: `guided-frontend` classifies existing, web app, or website; `guided-coding` still adapts at implement time when no prior design decision exists. Packs stay out of `skills/`.
- Hosts: Kiro, Grok, OpenCode, Zed, Codex, and DeepSeek Harness (dsh). Codex and dsh install skills to `~/.agents/skills` (shared with Zed) and routing to `~/.codex/AGENTS.md` / `~/.dsh/AGENTS.md`. Sync checks four skill roots; Zed/Codex/dsh share one. Do not also install under `~/.dsh/skills` when the shared root already holds guided skills.
- Codex + dsh parity: every host list and host config surface must include both (see `tests/test_codex_parity.py`). Codex rapid lane needs `sandbox_workspace_write.network_access` for localhost; dsh sandbox is filesystem-only (network not gated). Missing Playwright is SKIP. No OpenCode primaries / Zed profiles on Codex or dsh — skills + sandbox only.
- Not started: shorten `guided-plan`, score eval scenarios offline, and do not add OpenCode agents for docs or infra.
- Decision 2026-03-16: `guided-release-the-beast` is the session orchestrator exception to no-auto-chain. Exit = rapid `RAPID: PASS` with receipt; SKIP is not pass; buddy never overridden. Phase skills alone still stop.
