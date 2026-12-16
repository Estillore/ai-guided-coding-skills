# Guided skills (DeepSeek Harness / dsh)

Global defaults for DeepSeek Harness (`dsh`). Project `AGENTS.md` (and
nested candidates) still win when closer to the working directory.
User-global chain starts at `$DSH_HOME/AGENTS.md` (default `~/.dsh/AGENTS.md`),
then `~/.agents/AGENTS.md`.

## Guided family

Install skills to `~/.agents/skills` (user) or `.agents/skills` (repo). Do
**not** also copy into `~/.dsh/skills` when the shared Agent Skills root
already holds them — dsh scans both, and same-name entries would load twice
from two roots.

Skill-filesystem precedence (nearest same-name wins; lower rank first):

1. `<project>/.dsh/skills` (rank 100)
2. `<project>/.agents/skills` (rank 200)
3. `Config.customSkillDirs` (rank 300)
4. `$DSH_HOME/skills` / `~/.dsh/skills` (rank 400)
5. `$DSH_AGENTS_HOME/skills` / `~/.agents/skills` (rank 500)

Exclusive trigger order (load one, then stop):

1. teach / coach / pair / Odin → `/guided-buddy`
2. release the beast / session-wide orchestration → `/guided-release-the-beast`
3. mental model / repo-map → `/guided-docs`
4. design / layout / visual direction → `/guided-frontend`
5. plan / architecture → `/guided-plan`
6. explicit TDD / coverage gate → `/guided-tdd`
7. implement / fix → `/guided-coding`
8. clean structure, no new behavior → `/guided-refactoring`
9. review findings → `/guided-review`
10. run checks / evidence → `/guided-verify`
11. infra / growth roadmap → `/guided-infra`

Do not auto-chain. Name the next skill in one line, then stop.

Exception: `/guided-release-the-beast` chains phases until rapid testing
`RAPID: PASS` (receipt required). `SKIP` is not a pass. Teaching still
yields to `/guided-buddy`.

## Host capabilities

dsh can edit the workspace and run a shell under the active permission
preset (factory default `workspace-write` + approval `ask` in
`~/.dsh/settings.yaml`, overridable with `DSH_PERMISSION_MODE`). Prefer
that preset so `validate-plan`, `docs/plans/current.json`,
`docs/repo-map.json`, mobile/db/js harness lanes, and blast-radius fixes
can run.

The sandbox confines **filesystem** effects only (`read-only` /
`workspace-write` / `danger-full-access`). It does not gate network. When
approval `ask` blocks a command, report `EVIDENCE: ... -> SKIP` with the
host limit — never invent a PASS.

There is no OpenCode-style primary/subagent set and no Zed profile tool
set for guided phases. Skills carry the phase contract. Optional MCP
snippets live in `mcp/dsh-cordis.patch.yml` (PHP auditors + Playwright;
all `disabled: true` until pasted and flipped). Subagents exist in dsh
but are not required for guided phases.

## Rapid testing

`/guided-verify` may run `guided_run.py rapid` against a local or staging
app. Needs shell under `workspace-write` (and approval when `ask` is on).
Install Playwright once (`pip install playwright && playwright install
chromium`); that step may prompt for approval. Missing Playwright →
Layers 2–3 SKIP, never PASS. Details:
`skills/guided-verify/references/rapid-testing.md`.

## Memory and plans

- Replace the `## Guided` section of the project `AGENTS.md`.
- Create `docs/guided-memory.md` only when `AGENTS.md` is absent.
- Overwrite `docs/plans/current.json`. Do not write `docs/plans/<slug>.json`.

## Evidence

End every guided run with:

`EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP> (<one-line why>)`
