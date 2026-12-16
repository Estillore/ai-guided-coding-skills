# Release the beast — working principles

Guided-native wording. Use these when they shape a decision. Skip restating Ponytail, blast radius, or Documentation is Truth — those live in the family contract.

## Attack the premise

When two or more fixes for the same failure have already failed, stop adding variants. Write the shared premise in one line, design a check that would falsify it, run that check, then fix from the result. This binds the rapid-failure loop: do not burn iterations on the same wrong theory.

## Subtract before you add

Remove dead code, unused paths, and weight before building on them. Prefer deletion and simplification over a new layer.

## Minimize reader load

Collapse one-caller wrappers. Shrink mutable scope. Prefer the shape a later reader can hold in one glance.

## Model the domain

Encode stateful logic as a state machine, typed model, or table — not a scatter of conditionals that re-derive the same rules.

## Boundary discipline

Validate at system boundaries (HTTP, CLI, queue, DB edge). Keep business logic pure and free of I/O and framework shape. (Also cited in `docs/family-contract.md`.)

## Idempotent operations

Commands, sync, and retry steps must converge to the same end state when repeated. Prefer upserts and explicit desired-state over "run once" side effects.

## Separate shared state before concurrent writers

If two writers can touch the same state, introduce an explicit ownership boundary (queue, lock, single writer, or partitioned keys) before adding concurrency.

## Prove it works

Verify against the real artifact: real browser (rapid), real DB, real harness. "It compiles" or an inconclusive / wrong-surface check is not a pass. Prefer harness or real-artifact evidence in the `EVIDENCE:` line when both exist.

## Fix root causes

Trace a symptom to the first place it went wrong. A guard is a fix only when the state it handles is legitimate; otherwise fix the producer.

## Sequence verifiable units

Ship small units. Verify each before starting the next. (Also in the family contract.)

## Test behavior, not implementation

Assert outcomes the user or caller can observe. Avoid tests that freeze private structure unless the structure is the contract.

## Explain the number

Before trusting a measured number (latency, count, coverage, score), name what limits it and whether the surface matches the claim.

## Autonomy on reversible work

Never block on the human for reversible edits, tests, or local tool installs. Surface only irreversible actions, real product or preference calls, or dead ends with evidence.

## Encode lessons in structure

A repeated verbal instruction becomes a lint, test, or harness script so the next run cannot forget it.

## Experience first on UX tradeoffs

When a UX choice is unclear, prefer a running prototype or rapid observation over a long preference debate. Hand genuine product taste calls to the owner.

## Writing style (session replies)

Short declarative sentences. Lead with what changed for the user. Evidence for every claim. No filler. Checkpoint rows for long runs; final report when stopping.
