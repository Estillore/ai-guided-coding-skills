# Lean Quality Rules

Apply only the rules that match the detected language or framework. Keep them short. Never dump the full list.

## Language-agnostic (always)

- Fail fast and explicitly. Never swallow errors.
- Prefer the smallest change that solves the problem (Ponytail).
- Match the project’s existing style and the official documentation of the libraries in use (Documentation is Truth).
- Use parameterized queries / prepared statements. Never concatenate user input into SQL.
- Validate at the boundary. Keep domain rules enforced where they cannot be bypassed (DB constraints preferred for invariants).
- Keep functions and files focused. Prefer early returns and flat control flow.
- Security: never trust client input; protect auth, secrets, and data.

## Comments (language-agnostic)

- Default to no comment. Prefer a clearer name or an extracted function over a comment.
- Keep a comment only for: why (non-obvious intent, business rule, or a workaround with a link or ticket); warnings, invariants, security, or performance caveats; a TODO with an owner or ticket; public API docs where the language or framework convention expects them (PHPDoc only for untyped or array shapes, TSDoc/rustdoc/godoc on exported items only), one line when possible.
- Never narrate what the code does, restate names or types, add section-banner comments, keep commented-out code, or write changelog-style comments.
- Put the one-sentence why for a decision in the reply, not in a code comment. `guided-buddy` may explain more in chat, not in code comments.

## TypeScript (when .ts / .tsx or tsconfig present)

- Treat the code as if `strict: true` is on.
- Prefer discriminated unions for different states instead of optional properties.
- Prefer `satisfies Type` over `as Type`.
- Prefer `unknown` + type narrowing over `any`.
- Use `import type { ... }` for type-only imports.
- Keep types as simple as possible. Add generics or advanced utility types only when they remove clear duplication that already exists.

## React / Next.js

- Default to Server Components.
- Add `'use client'` only when the component truly needs browser APIs, event handlers, or client state.
- Fetch independent data in parallel. Never create sequential waterfalls.
- Keep client components small.
- Prefer moving logic and data fetching to the server when possible.

## Plain JavaScript

- Use only the Ponytail ladder and language-agnostic rules.
- A clean JS structure should convert to TypeScript with almost no structural changes.

## PHP / Laravel PHP (when .php or composer.json with laravel/framework)

- Start with `declare(strict_types=1);` whenever possible.
- Prefer typed parameters, return types, and typed properties.
- Prefer early returns and flat control flow.
- Reach for built-in PHP functions and the standard library (or Laravel helpers that match official docs) before custom helpers.
- Prefer simple functions or small focused classes. Avoid god classes unless the project already uses them.
- Fail fast. Throw exceptions or return clear error values.
- For Laravel: follow official Laravel docs for the detected major version (routing, Eloquent, validation, queues, middleware, etc.). Prefer Eloquent conventions and form requests when the project uses them. Use database constraints for invariants when possible.

## Rust / Laravel Rust (Rust when Cargo.toml is present; Laravel Rust when Laravel markers are also present)

- Prefer `Result` and `Option` over panics. Avoid `.unwrap()` / `.expect()` on production paths unless the invariant is truly impossible to violate.
- Use `?` for error propagation. Prefer structured errors over stringly-typed ones when the project already does.
- Respect ownership and borrowing. Prefer references and avoid unnecessary clones.
- Use the type system for invariants (newtypes, enums).
- For Laravel Rust: follow the official Laravel Rust documentation and conventions (file-based routes, `#[model]`, `#[validate]` / input structs, `#[job]`, workflows, Inertia, etc.). Leverage compile-time checks for columns, validation, and authorization. Use the provided macros and typed query helpers. Keep the async style of Axum + Tokio. Official docs take priority over generic Rust patterns when they differ.

## Go / Laravel Go (Go when go.mod is present; Laravel Go when Laravel markers are also present)

- Check and handle every error. Prefer wrapping with `%w` for context.
- Pass and respect `context.Context` for cancellation and deadlines.
- Prefer explicit, simple Go. Avoid unnecessary abstraction.
- Use standard library and the project’s existing patterns first.
- For Laravel Go: follow the official Laravel Go documentation and idiomatic Go style. Routes in `routes/`, handlers as ordinary `http.Handler`s, models as plain structs, explicit wiring in `services/services.go`, migrations as Go functions. Use the built-in conventions for validation, queues, workflows, and Inertia. Official docs take priority. Keep the code simple and reviewable.

## React Native / Expo (when `expo` or `react-native` is in package.json, or app.json/app.config.* has `expo`)

- Use function components and hooks. Keep business logic and data fetching in hooks, services, or the state layer, not in screen components.
- Follow the project's router: Expo Router file-based routes in `app/` when present, otherwise the existing navigator.
- Prefer Expo SDK modules and config plugins over manual native edits; keep the project on the managed workflow unless it already ejected.
- Respect the New Architecture: use libraries that support it, and avoid deprecated APIs the current React Native docs mark as removed.
- Style with the project's styling approach; use `SafeAreaView`/`useSafeAreaInsets`, `KeyboardAvoidingView`, and platform checks (`Platform.OS`, `.ios/.android` files) instead of hardcoded insets.
- Lists use `FlatList`/`FlashList` with stable keys; avoid heavy work on the JS thread during animations.
- TypeScript strict mode applies when the project uses TypeScript.

## SwiftUI (iOS) (when an Xcode project or Package.swift contains `import SwiftUI`)

- Each piece of state has one owner: `@State` for view-local state, `@Binding` to pass it down, `@Observable` models (or the project's existing `ObservableObject`) for shared state.
- Compose small views; extract subviews instead of growing one `body`.
- Keep networking and business logic out of views; put it in models, services, or the project's existing layer.
- Use `async`/`await` and structured concurrency; update UI state on the main actor.
- Support Dynamic Type, VoiceOver labels, and safe areas; use system colors and semantic styles.
- Run SwiftLint or `swift-format` when the project configures them. Follow the Swift API Design Guidelines.

## Jetpack Compose (Android) (when a Gradle project uses `androidx.compose` and is not KMP)

- Unidirectional data flow: state flows down, events flow up. Expose screen state from a `ViewModel` as `StateFlow` collected with lifecycle awareness.
- Hoist state to the caller; keep composables stateless where practical and side-effect free.
- Watch recomposition: use stable parameters, `remember`/`derivedStateOf` where they help, and lazy lists with keys.
- Follow the official Guide to app architecture (UI layer, optional domain layer, data layer with repositories).
- Support TalkBack semantics, font scaling, edge-to-edge insets, and system back.
- Run ktlint or detekt and Android lint when the project configures them. Follow the Kotlin style guide.

## Flutter (when pubspec.yaml depends on the Flutter SDK)

- Compose small widgets; prefer `const` constructors and `const` widgets where possible.
- Keep business logic out of widgets; follow the official Flutter architecture guide (views + view models, repositories, services) or the project's existing pattern.
- Use the project's state management (for example Provider, Riverpod, Bloc) consistently; do not introduce a second one.
- Keep null safety strict; avoid `!` unless the invariant is guaranteed.
- Use `SafeArea`, `MediaQuery`, and adaptive layouts for notches, keyboards, and screen sizes.
- Run `dart format` and `flutter analyze`; enable `flutter_lints` or the project's lint package.

## Ionic (when ionic.config.json or an @ionic/* dependency is present)

- Follow the idioms of the detected variant: Angular (standalone components, signals/RxJS as the project does), React (hooks, Ionic React Router), or Vue (Composition API, Ionic Vue Router).
- Use Ionic components (`ion-*`) for navigation, modals, and platform styling rather than custom HTML equivalents.
- Access native features through Capacitor plugins; check `Capacitor.isNativePlatform()` / `getPlatform()` before platform-specific behavior.
- Lazy-load pages and routes as the framework variant recommends.
- Handle safe areas with Ionic's CSS variables (`--ion-safe-area-*`) and keep components accessible (labels, roles, focus).

## Kotlin Multiplatform / Compose Multiplatform (lighter)

- Put shared logic in `commonMain`; keep platform code in `androidMain`/`iosMain` behind `expect`/`actual` or interfaces.
- Do not leak platform types into common APIs.
- Compose Multiplatform UI follows the Compose rules above where they apply.
- Run `./gradlew allTests`.

## Database schema & queries

Treat schema and queries as one concern. The schema exists to make the current queries simple and correct.

**Schema**
- Smallest table that satisfies the *current* need (YAGNI). No speculative columns.
- Explicit primary key. Add foreign keys and indexes only for columns you actually query or join on.
- Prefer clear, readable DDL or the project’s existing migration style (Documentation-is-Truth).
- Avoid over-normalization and clever abstractions. Boring and obvious wins.
- Show the exact migration or `CREATE`/`ALTER` to apply.

**Queries**
- Always use prepared statements or parameterized queries. Never concatenate user input into SQL.
- Prefer explicit column lists over `SELECT *`.
- Keep the first version of the query clear and readable. Optimize only after it works.
- Prefer simple JOINs + WHERE over deeply nested subqueries when both are correct.
- Put data access in a dedicated place (repository, query file, or data layer).
- Use transactions when multiple statements must succeed or fail together.

**Shared rules**
- Lazy ≠ negligent: keep real constraints (NOT NULL, unique, FK) and validation that protect data integrity.
- Schema is justified by real queries; queries stay simple because the schema is not over-engineered.
- Design standards, legacy schema audit (`db-audit`), and live refactoring: [database design reference](database-design.md).

## Detection hints

Detect from:
- `package.json` / `tsconfig.json` → JS/TS / React / Next.js
- `composer.json` → PHP / Laravel PHP
- `Cargo.toml` + Laravel markers (`laravel new --rust`, Axum/Tokio usage, `laravel` crate) → Laravel Rust
- `go.mod` + Laravel markers (`laravel new --go`, `routes/` + `services/services.go` layout, Laravel Go packages) → Laravel Go
- `package.json` with `expo` / `react-native`, or `app.json` / `app.config.*` with `expo` → Expo / React Native
- Xcode project or `Package.swift` + `import SwiftUI` → SwiftUI; Gradle + `androidx.compose` → Jetpack Compose; Kotlin `multiplatform` plugin → KMP
- `pubspec.yaml` with `sdk: flutter` → Flutter
- `ionic.config.json` or `@ionic/*` deps → Ionic (note Angular / React / Vue variant); `capacitor.config.*` alone → Capacitor
- Mobile stacks: see `references/mobile.md` for detection details, testing, device checks, and release notes.
- Other languages: apply language-agnostic rules + official documentation of that language/framework. Prefer the project’s existing style.

Record the detected framework + major version + “source of standards: official docs” in project memory.

## Official Documentation Links (Documentation is Truth)

Always prefer the current official documentation of the detected framework over training data. Use these canonical starting points (version is detected from the project; fall back to latest stable if unclear):

| Framework | Official docs (start here) | Notes |
|-----------|----------------------------|-------|
| **Laravel PHP** | https://laravel.com/php/docs/13.x | Use the matching major version (12.x, 13.x, etc.) detected from `composer.json` / `composer.lock`. Current stable is 13.x. |
| **Laravel Rust** | https://laravel.com/rust/docs | 0.x beta. Official source of truth for Axum/Tokio-based Laravel Rust conventions. |
| **Laravel Go** | https://laravel.com/go/docs | 0.x beta. Official source of truth for net/http-based Laravel Go conventions. |
| **Next.js** | https://nextjs.org/docs | Match the major version in the project. |
| **React** | https://react.dev | Current official React docs. |
| **TypeScript** | https://www.typescriptlang.org/docs | |
| **PHP** | https://www.php.net/docs.php | |
| **Rust** | https://doc.rust-lang.org/book/ | Language book + std docs. Laravel Rust docs take priority when both apply. |
| **Go** | https://go.dev/doc/ | Language docs + stdlib. Laravel Go docs take priority when both apply. |
| **JavaScript** | https://developer.mozilla.org/en-US/docs/Web/JavaScript | MDN reference. Check Baseline / browser support for newer APIs. |
| **Python** | https://docs.python.org/3/ | Match the Python version in the project (`.python-version`, `pyproject.toml`, lockfile). |
| **MySQL** | https://dev.mysql.com/doc/refman/9.7/en/ | Match the server major version (8.4 or 9.7 LTS, 26.x innovation). Current LTS is 9.7. |
| **Tailwind CSS** | https://tailwindcss.com/docs | Match the installed major (v3 config vs v4 CSS-first). Current docs are v4. |
| **shadcn/ui** | https://ui.shadcn.com/docs | Match the project's component style and `components.json`. |
| **Docker** | https://docs.docker.com/ | Dockerfile, Compose, and Build docs. |
| **Expo** | https://docs.expo.dev/ | Router: https://docs.expo.dev/router/introduction/ · New Architecture: https://docs.expo.dev/guides/new-architecture/ · Unit testing: https://docs.expo.dev/develop/unit-testing/ · EAS Build: https://docs.expo.dev/build/introduction/ · EAS Update: https://docs.expo.dev/eas-update/introduction/ |
| **React Native** | https://reactnative.dev/docs/getting-started | New Architecture: https://reactnative.dev/architecture/landing-page · Testing: https://reactnative.dev/docs/testing-overview · RNTL: https://oss.callstack.com/react-native-testing-library/ |
| **SwiftUI** | https://developer.apple.com/documentation/swiftui | Swift: https://developer.apple.com/documentation/swift · Testing in Xcode: https://developer.apple.com/documentation/xcode/testing · Swift Testing: https://developer.apple.com/documentation/testing · XCTest: https://developer.apple.com/documentation/xctest · UI testing: https://developer.apple.com/documentation/xcuiautomation · Style: https://www.swift.org/documentation/api-design-guidelines/ |
| **Jetpack Compose** | https://developer.android.com/develop/ui/compose | Architecture: https://developer.android.com/topic/architecture · Compose testing: https://developer.android.com/develop/ui/compose/testing · Espresso: https://developer.android.com/training/testing/espresso · Kotlin style: https://developer.android.com/kotlin/style-guide |
| **Flutter** | https://docs.flutter.dev/ | Testing: https://docs.flutter.dev/testing/overview · Integration tests: https://docs.flutter.dev/cookbook/testing/integration/introduction · State management: https://docs.flutter.dev/data-and-backend/state-mgmt/options · Architecture: https://docs.flutter.dev/app-architecture/guide · Performance: https://docs.flutter.dev/perf · Deployment: https://docs.flutter.dev/deployment · Dart style: https://dart.dev/effective-dart/style |
| **Ionic** | https://ionicframework.com/docs | Angular: https://ionicframework.com/docs/angular/overview · React: https://ionicframework.com/docs/react · Vue: https://ionicframework.com/docs/vue/overview · Testing: https://ionicframework.com/docs/angular/testing (also `/react/testing`, `/vue/testing`) |
| **Capacitor** | https://capacitorjs.com/docs | Plugins: https://capacitorjs.com/docs/plugins |
| **Kotlin Multiplatform** | https://kotlinlang.org/docs/multiplatform.html | Compose Multiplatform: https://www.jetbrains.com/help/kotlin-multiplatform-dev/compose-multiplatform.html |
| **Device flows (Maestro)** | https://docs.maestro.dev/ | Cross-platform mobile UI flows. |

**Rule**: When a framework is detected, open or consult its official docs page for the relevant topic (routing, models, validation, queues, etc.) before recommending a pattern. The project’s existing consistent conventions come second; generic training-data patterns come last.

**Freshness**: Before following a framework's docs, detect the installed version from the lockfile or manifest (`package-lock.json`, `composer.lock`, `Cargo.lock`, `go.sum`, etc.), fetch the live official docs for that version, and prefer them over memory. If the project is behind the current stable major, note it once; do not auto-upgrade. A weekly check refreshes this docs table and opens a PR when a listed framework releases an update. On Codex, live doc fetches need network (`sandbox_workspace_write.network_access = true` or equivalent). On DeepSeek Harness (dsh), the sandbox does not gate network; approval `ask` may still prompt. If network or approval is blocked, use lockfile version + cached memory and say so — do not invent a freshness PASS.
