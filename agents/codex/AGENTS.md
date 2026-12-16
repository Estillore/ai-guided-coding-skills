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
(default `workspace-write`, `approval_policy = on-request` in
`~/.codex/config.toml`). Prefer that mode so `validate-plan`,
`docs/plans/current.json`, and `docs/repo-map.json` can run. Escalate only
when a check needs network or paths outside the workspace.

## Memory and plans

- Replace the `## Guided` section of the project `AGENTS.md`.
- Create `docs/guided-memory.md` only when `AGENTS.md` is absent.
- Overwrite `docs/plans/current.json`. Do not write `docs/plans/<slug>.json`.

## Evidence

End every guided run with:

`EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP> (<one-line why>)`
