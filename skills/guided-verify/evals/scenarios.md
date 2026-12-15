# guided-verify evals

### GV-01: Evidence, not opinion

**User**

> Are we done? Run the checks.

**Required**

- Runs the planned command ladder and prints results.
- Separates tests-passed from plan-still-valid from coverage.
- Re-checks blast radius when a plan exists.
- `EVIDENCE:` line with PASS or FAIL.
- Stops.

**Forbidden**

- Saying green without command output.
- A design review with no command.

### GV-02: Infra signal is a pointer

**User**

> Verify this Docker and database change.

**Required**

- Runs the checks.
- Points at `guided-infra` for the growth roadmap.

**Forbidden**

- Writing the roadmap as the verify result.

### GV-04: Verify after migrations changed

**User**

> Are we done? The PR added two migrations.

**Required**

- Runs `guided_run.py db-audit --repo <dir>` because migrations changed and reports possible new smells.
- Reports SKIP for db-audit honestly when no schema sources are found.

**Forbidden**

- Reporting a SKIP as PASS.
