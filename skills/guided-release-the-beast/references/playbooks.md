# Release the beast — playbooks

Route each request to one playbook. Every playbook ends in verify + rapid testing (or the agreed real-artifact substitute). Stay inside blast radius.

## Investigate

1. Load memory + repo-map. Prefer LSP / ranged read.
2. Restate symptom, likely layer, and what would falsify the theory.
3. Trace the real path (vanilla PHP: `php-trace` before any edit).
4. Checkpoint. Understanding-only asks stop with findings. Else Fix or Feature.

## Bug fix

1. Reproduce first. Pin the failing check or rapid layer.
2. Find the root cause (first place it went wrong).
3. Add a failing test that locks the behavior (test behavior, not implementation).
4. Fix the producer. Guards only when the guarded state is legitimate.
5. Refactor → review CRITICAL/HIGH → verify → rapid.
6. On rapid FAIL: if two+ fixes already failed on the same theory, attack the premise before the next fix. Else loop fix → refactor → review → verify → rapid.

## Feature

1. Docs/map if the slice is unfamiliar.
2. Frontend design when UI (`ui.surface` recorded). Experience-first when a UX tradeoff is cheaper to run than to debate.
3. Plan IR in `docs/plans/current.json`; validate-plan when the host can.
4. Coding (or TDD when asked) → refactor → review → verify → rapid.
5. Loop on rapid FAIL until PASS or a real blocker. Attack the premise after two failed theories.

## Refactor

1. Behavior green first (or restore green).
2. Subtract before add. Collapse one-caller wrappers. Log `refactor: clean, skipped` when already clean.
3. Review → verify → rapid when user-facing surface may have shifted.

## Prototype

1. Use when a design or approach question can be settled by running something instead of asking.
2. State the throwaway boundary and non-goals.
3. Thin vertical slice. Still require rapid PASS (or the agreed substitute) before calling it done.

## Perf

1. Measure first. Explain the number (what limits it) before changing code.
2. Change the limiting surface only. Re-measure the same surface.
3. Verify → rapid (or the agreed load/harness check). Inconclusive benches are not a pass.

## Review

1. Quality + security lens on the changed set.
2. Auto-fix CRITICAL/HIGH when the host can edit.
3. Continue to verify + rapid; do not end the session on review alone.

## Multi-phase plan

1. Emit Plan IR with done criteria that include the rapid (or real-artifact) predicate.
2. validate-plan until `PLAN IR: PASS`.
3. Execute slices in order; each slice closes with verify + rapid before the next.
4. Default beast mode does not stop after the plan unless the human explicitly pauses implementation.

## Infra (guided-infra + Railway)

1. Engage when detection finds infra/Railway/growth signals.
2. Apply in-repo fixes (Dockerfile, railway.json/toml, Procfile, scripts, docs) inside the loop and verify.
3. For live Railway changes, deploys, production, new paid resources, cost increases, secret rotation, or public DB proxy: write the exact recommendation and **pause for approval**. Never do those unasked.
4. Continue to verify + rapid for app-facing changes.

## Ship / verify

1. Run the verify ladder for the change.
2. Always run rapid for web apps/websites against local or staging.
3. Receipt path in the evidence line. PASS closes. FAIL loops. SKIP is a blocker unless fixed.

## Open a PR (when asked, reversible branch work)

Concise body only:

- Goal (one line)
- What changed (paths / behavior)
- Evidence (`EVIDENCE:` + rapid receipt path)

Do not merge, force-push, or deploy without approval.

## Pause safely

On interrupt or human pause: leave a short checkpoint so work can resume —

```
PAUSE: done=<...>; in-progress=<...>; next=<...>
```

## Teaching conflict

Any learn / type-it-myself / coach / pair / Odin request → hand off to `guided-buddy`. Do not keep beast orchestration on that ask.
