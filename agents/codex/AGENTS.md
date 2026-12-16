# Guided skills (Codex)

Global defaults for OpenAI Codex (CLI, IDE extension, cloud agent). Project
`AGENTS.md` files still win when closer to the working directory.

## Guided family

Install skills to `~/.agents/skills` (user) or `.agents/skills` (repo). Codex
scans those roots per current docs; `~/.codex/skills` is legacy only.

Exclusive trigger order (load one, then stop):

1. teach / coach / pair / Odin → `$guided-buddy`
2. mental model / repo-map → `$guided-docs`
3. design / layout / visual direction → `$guided-frontend`
4. plan / architecture → `$guided-plan`
5. explicit TDD / coverage gate → `$guided-tdd`
6. implement / fix → `$guided-coding`
7. clean structure, no new behavior → `$guided-refactoring`
8. review findings → `$guided-review`
9. run checks / evidence → `$guided-verify`
10. infra / growth roadmap → `$guided-infra`

Do not auto-chain. Name the next skill in one line, then stop.

## Host capabilities

Codex can edit the workspace and run a shell inside the active sandbox
(default `sandbox_mode = "workspace-write"`, `approval_policy = "on-request"`
in `~/.codex/config.toml`). Prefer that mode so `validate-plan`,
`docs/plans/current.json`, `docs/repo-map.json`, mobile/db/js harness
lanes, and blast-radius fixes can run.

Workspace-write keeps outbound network off by default. Enable it when a
lane must reach localhost or staging (rapid testing, live `db-audit`):

```toml
[sandbox_workspace_write]
network_access = true
```

Escalate only when a check needs broader network or paths outside the
workspace. When the sandbox or approval policy blocks a command, report
`EVIDENCE: ... -> SKIP` with the host limit — never invent a PASS.

There is no OpenCode-style primary/subagent set and no Zed profile tool
set. Skills carry the phase contract. Optional MCP snippets live in
`mcp/codex-config.toml` (PHP auditors + Playwright; all disabled by
default).

## Rapid testing

`$guided-verify` may run `guided_run.py rapid` against a local or staging
app. Needs shell + loopback (or staging HTTPS with `--staging`). Install
Playwright once (`pip install playwright && playwright install chromium`);
that step usually needs network/approval. Missing Playwright → Layers 2–3
SKIP, never PASS. Details: `skills/guided-verify/references/rapid-testing.md`.

## Memory and plans

- Replace the `## Guided` section of the project `AGENTS.md`.
- Create `docs/guided-memory.md` only when `AGENTS.md` is absent.
- Overwrite `docs/plans/current.json`. Do not write `docs/plans/<slug>.json`.

## Evidence

End every guided run with:

`EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP> (<one-line why>)`
