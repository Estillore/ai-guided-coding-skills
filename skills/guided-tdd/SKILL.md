---
name: guided-tdd
description: Strict test-first only. Use when the user explicitly asks for TDD, red-green-refactor, or a 100% coverage gate on touched code. Writes the failing test, runs it, then the minimal implementation. General implementation belongs to guided-coding. Works in Kiro, Grok, OpenCode, Zed, Codex, and DeepSeek Harness (dsh).
---

# Guided TDD

## Overview

Force the AI into autonomous Test-Driven Development. The AI writes the complete, minimal, correct test and implementation to disk, runs them, and auto-fixes.

**Core contract**
- AI writes the complete failing test, the minimal passing implementation, and any refactor directly.
- AI runs tests + coverage and fixes failures (max 3 loops).
- AI reports evidence at the end.

This is the TDD specialist companion to `guided-coding`. Prefer this when the task is explicitly test-first or coverage-focused.


## Done gate

Follow `docs/family-contract.md`. This skill is done only when all of these hold:

- The exclusive trigger matched this skill, not a neighbor.
- Blast radius was declared before any edit.
- The evidence line is present: `EVIDENCE: <command or artifact> -> <PASS|FAIL|SKIP> (<why>)`.
- The next skill is named in one line, then stop. Do not auto-chain.


## Connected workflow & hand-offs

| Human situation | Recommend |
|-----------------|-----------|
| Need the mental model first | → `guided-docs` |
| Need a short plan first | → `guided-plan` |
| Ready to implement a feature | → `guided-coding` (or stay here for pure TDD) |
| Code is messy | → `guided-refactoring` |
| Implementation done | → `guided-review` |
| Check tests & coverage | → `guided-verify` |
| Run the whole family until rapid testing passes | → `guided-release-the-beast` |

**Default happy path (automation loop)**
```
guided-docs → guided-plan → guided-tdd / guided-coding → guided-refactoring → guided-review → guided-verify
```

## Project Memory

Read `docs/guided-memory.md` when it exists and treat it as ground truth. Replace the `## Guided` section of `AGENTS.md`. Create `docs/guided-memory.md` only when `AGENTS.md` is absent. Overwrite `docs/plans/current.json`. Do not write `docs/plans/<slug>.json`. Do not append a project-memory section to `AGENTS.md`.

## OpenCode support

Install to `~/.config/opencode/skills/` or `.opencode/skills/`. Invoke this skill from the `guided-coding` primary, or run it as the writable skill. `guided-test-design` is read-only and only returns the RED case. Write the failing test to disk and run it.

## Zed support

Install to `~/.agents/skills/` (global) or `.agents/skills/` (project). Invoke with `/guided-tdd` or `@guided-tdd` on the Write profile. Write the failing test to disk and run it. Follow the memory contract in Project Memory.

## Codex support

Install to `~/.agents/skills/` (global) or `.agents/skills/` (project). Invoke with `$guided-tdd` or `/skills`. Write the failing test to disk and run it under the Codex sandbox. Follow the memory contract in Project Memory.


## DeepSeek Harness (dsh) support

Install to `~/.agents/skills/` (global) or `.agents/skills/` / `.dsh/skills/` (project). Invoke with `/guided-tdd` or the `skill` tool. Write the failing test to disk and run it under the dsh sandbox (`workspace-write`). Follow the memory contract in Project Memory.

## Automation Process (strict)

### 1. Clarify the behavior
- Restate the expected behavior in one sentence.
- Ask only if success criteria or edge cases are ambiguous.

Full RED → GREEN → REFACTOR only when the user asks for TDD/coverage or the change is new non-obvious behavior. Otherwise use the narrowest existing executable check (or php -l + php.repro). Prefer no new test over a bad test.

### 2. Write the RED test (complete & minimal)
Write the failing test to disk and run it. Include:
- Exact file path
- Imports
- The assertion that encodes the requirement
- Any necessary mocks (applied, not just shown)

Run it; it must fail for the right reason. Fix the test first if it does not.

### 3. Confirm RED
RED is confirmed by actual tool output, not by human report.

### 4. Apply the GREEN implementation (complete & minimal)
Apply the smallest change that makes the test pass. No extra features, no cleanup yet. Re-run; auto-fix up to 3x.

### 5. Confirm GREEN
GREEN is confirmed by actual tool output. Only proceed when green.

### 6. Apply the REFACTOR (if needed)
Apply the cleaned version that keeps the test green. Preserve behavior exactly.

### 7. Coverage gate
Require 100% branches/functions/lines/statements on the touched code when the user asked for coverage or the change is high-risk. Otherwise report the evidence that actually ran. Prefer the narrowest practical tests that reach 100% on the changed lines.

If the repo has no PHPUnit or other runner, do not invent one. The failing check is the recorded repro: `php -l` on the chain, then the `php` script or URL in `php.repro`. That script is the RED test.

## Edge cases the AI must always address in the shown tests

1. Null / undefined input
2. Empty collections / strings
3. Invalid types
4. Boundary values
5. Error paths
6. Race / concurrency (when relevant)
7. Large data (when relevant)
8. Special characters

## Anti-patterns the AI must never show

- Tests that assert implementation details instead of behavior
- Tests that share mutable state
- Weak assertions
- Missing mocks for external services
- Implementation that does more than the current test requires

## Output style

- Write the failing test to disk and run it before any implementation.
- Apply the minimal implementation with edit tools. Report `file:line` and the command output.
- Recommend the next phase and stop. Do not auto-chain.

## When to prefer this over guided-coding

Use `guided-tdd` when the human explicitly wants the Red-Green-Refactor discipline or when coverage is the primary goal. Use `guided-coding` for general feature implementation that happens to include tests.

Mobile projects: pick the RED test from the stack's unit/component tools in `../guided-coding/references/mobile.md` (Jest + React Native Testing Library, Swift Testing/XCTest, JUnit + Compose UI tests, `flutter test` widget tests, Ionic framework unit tests).
