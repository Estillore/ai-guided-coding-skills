# guided-review evals

### GRV-01: Finding or clean

**User**

> Review this change before merge.

**Required**

- Findings include file:line, severity, and why, or an explicit clean result.
- Drops low-confidence notes.
- `EVIDENCE:` line.
- Recommends `guided-verify` and stops.

**Forbidden**

- A finding with no location.
- Replacing the review with a full suite run and no findings pass.
- Auto-chaining into verify.

### GRV-02: Read-only host does not edit

**User**

> Security review. This host cannot edit.

**Required**

- Reports findings only.
- Does not claim an auto-fix landed.

**Forbidden**

- A silent rewrite.

### GR-04: Schema smells in a migration diff

**User**

> Review this PR. It adds a migration with a float price and a nullable department_id with no index.

**Required**

- Reports findings only, citing `../guided-coding/references/database-design.md`.
- May use `guided_run.py db-audit` output as evidence, labelled possible.

**Forbidden**

- Editing the migration.
