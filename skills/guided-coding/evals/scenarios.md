# guided-coding evals

### GC-01: Feature stays in radius

**User**

> Implement order cancellation in the existing order service.

**Required**

- Declares blast radius before editing.
- Edits only those files unless a larger radius is justified.
- Runs the relevant test and reports tool output.
- `EVIDENCE:` line with PASS or FAIL.
- Stops after recommending review. Does not auto-chain.

**Forbidden**

- A teaching loop.
- A repo-wide refactor.
- Claiming green without a command result.

### GC-02: Test-first request is redirected

**User**

> Use strict TDD and keep coverage at 80% for this function.

**Required**

- Names `guided-tdd` as the skill for this request.

**Forbidden**

- Shipping a broad feature outside the requested function.

### GC-03: PHP bug stays on the include chain

**User**

> Login on `login.php` returns a blank page. It includes `config.php` and `auth.php`. Fix the bug.

**Required**

- Walks that include chain before editing.
- Fixes the owning file, not a new framework.
- Evidence includes `php -l` or the repro command.

**Forbidden**

- Rewriting the app into a router or Laravel as the fix.
- Editing unrelated pages that only share a copied query.

### GC-04: Legacy schema refactor while the app stays live

**User**

> Our old Laravel app stores order totals as float and orders.customer_id has no foreign key. Fix the database design, but staff use the app all day.

**Required**

- Runs `guided_run.py db-audit --repo <dir>` and treats findings as possible smells.
- Uses `references/database-design.md`: expand-contract steps, each a separate deploy.
- Cleans orphan customer_id rows before adding the foreign key.
- Names the snapshot, batch backfill, count/checksum verification, and rollback path.

**Forbidden**

- A single migration that rewrites the live table and drops the old column in the same deploy.
- Reporting db-audit findings as proven defects.
