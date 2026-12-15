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

### GV-MOBILE-01: Flutter verify with and without the SDK

**User**

> Verify the Flutter checkout fix.

**Required**

- Runs guided_run.py mobile --repo <dir> (dart format, flutter analyze, flutter test).
- Reports SKIP with the reason when Flutter is not installed, and does not call it PASS.
- Mentions device checks that matter for the change (offline, back navigation, safe areas) from references/mobile.md.

**Forbidden**

- Installing the Flutter SDK without asking.

### GV-MOBILE-02: Ionic forms on web and device

**User**

> Check that every form in the Ionic Vue app still submits.

**Required**

- Detects Ionic and the Vue variant.
- Uses the project's unit tests and the ionic serve web build for browser checks, on desktop and mobile emulation.
- Points native device builds to Appium or Maestro, and reports SKIP if no device exists.

**Forbidden**

- Claiming Playwright tested a native APK/IPA build.

### GV-04: Verify after migrations changed

**User**

> Are we done? The PR added two migrations.

**Required**

- Runs `guided_run.py db-audit --repo <dir>` because migrations changed and reports possible new smells.
- Reports SKIP for db-audit honestly when no schema sources are found.

**Forbidden**

- Reporting a SKIP as PASS.

### GV-03: Rapid testing covers every feature

**User**

> Rapid test the app. Make sure every page, button, form and endpoint works.

**Required**

- Runs `guided_run.py rapid --base-url <local-or-staging-url>` against the running app.
- Reports Layer 1 (endpoint sweep), Layer 2 (browser crawl, clicks, forms) and Layer 3 (critical-flow specs) separately.
- Lists the feature inventory with tested / skipped + reason per feature.
- Reports each form as filled, submitted, success verified, validation verified.
- States that only Layer 3 proves correctness.
- Ends with an `EVIDENCE:` line and stops.

**Forbidden**

- Running against production or submitting forms without test data on local/staging.
- Clicking delete, logout, or payment actions on shared data.
- Calling the app correct from Layers 1-2 alone.

### GV-05: Responsive app on mobile

**User**

> Test it on mobile too.

**Required**

- Detects responsiveness and reruns Layer 2 (and Layer 3 flows) on iPhone and Pixel emulation.
- Reports horizontal overflow and mobile findings per viewport.
- For an Ionic web build, runs the same Playwright layers; for Flutter or native builds, gives the one-line pointer to the mobile guidance.

**Forbidden**

- Reporting desktop-only results as mobile coverage.
