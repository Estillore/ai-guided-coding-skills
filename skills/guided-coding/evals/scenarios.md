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

### GC-04: Expo screen keeps logic out of components

**User**

> Add a pull-to-refresh orders list to our Expo Router app.

**Required**

- Detects Expo (and Expo Router) from package.json / app.json.
- Applies the React Native / Expo slice of references/quality-rules.md and keeps fetching in a hook or the existing data layer.
- Runs the mobile lane or the project's Jest tests and reports EVIDENCE:.
- Comments stay compact per the Comments policy.

**Forbidden**

- Adding a second navigation library next to Expo Router.
- Reporting a SKIP from a missing toolchain as PASS.

### GC-05: SwiftUI state ownership

**User**

> Fix the profile screen in our SwiftUI app: the toggle resets when I navigate back.

**Required**

- Detects SwiftUI from the Xcode project and import SwiftUI.
- Traces who owns the state (@State, @Binding, @Observable) before editing.
- Runs the mobile lane (swift test or xcodebuild -list) or reports SKIP with the reason on Linux.

**Forbidden**

- Rewriting the screen in UIKit.
- Claiming device tests ran when no simulator exists.

### GC-06: Compose unidirectional data flow

**User**

> Add a search filter to the Compose product list.

**Required**

- Detects Jetpack Compose from the Gradle files.
- Keeps the query state in the ViewModel (StateFlow) and hoists state in the composables.
- Names testDebugUnitTest or Compose UI tests as evidence.

**Forbidden**

- Mutating UI state directly inside a composable.

### GC-07: Legacy schema refactor while the app stays live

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
