# Changelog

## 2026-12-16 (dsh host parity)
- Rapid-testing docs list DeepSeek Harness (dsh) with the other hosts and
  document filesystem-only sandbox + approval `ask` notes. Missing
  Playwright stays SKIP, never PASS.
- dsh support section points at the rapid lane sandbox notes.

## 2026-12-16 (Codex rapid / host parity)
- Rapid-testing docs list Codex with the other hosts and document
  `sandbox_workspace_write.network_access` for localhost/staging under
  workspace-write. Missing Playwright stays SKIP, never PASS.
- Codex support section points at the rapid lane sandbox notes.

## 2026-12-15 (post-merge cleanup)
- Renumbered the duplicate rapid mobile eval scenario GV-04 to GV-05.
- `guided_run.py rapid --routes` accepts plain path strings, route objects, or a mix, and fails with `RAPID: FAIL invalid routes file ...` instead of a traceback.
- `guided_run.py rapid --help` / `-h` prints usage and exits 0.

## 2026-12-15 (database design)
- Points to the database design standards and live refactor playbook in ../guided-coding/references/database-design.md and to guided_run.py db-audit.

## 2026-12-15
- Added the rapid test lane: `guided_run.py rapid` runs an endpoint sweep, a headless Playwright crawl with click-through and full form exercise on desktop and mobile emulation, and written critical-flow specs, plus a feature inventory with per-feature coverage. See `references/rapid-testing.md`.
