# Mobile development (Expo/React Native, SwiftUI, Jetpack Compose, Flutter, Ionic, KMP)

Load this only when the project is a mobile app. Apply the matching slice of `quality-rules.md` plus the rows below. Depth order: Expo/React Native and native (SwiftUI, Jetpack Compose) first, then Flutter, then Ionic; Kotlin/Compose Multiplatform is lighter coverage.

## Detection

| Stack | Markers | Variant notes |
|-------|---------|---------------|
| Expo | `expo` in `package.json`; `app.json` with an `"expo"` key; `app.config.js/ts` | `expo-router` dep or an `app/` routes folder means file-based routing. Check the Expo SDK major in `package.json`. |
| React Native (bare) | `react-native` dep without `expo`; `metro.config.js`, `ios/` + `android/` | New Architecture is default on current RN; check `newArchEnabled` in `android/gradle.properties`. |
| SwiftUI (iOS) | `*.xcodeproj`/`*.xcworkspace` or `Package.swift` plus `import SwiftUI` in a `.swift` file | UIKit-only apps (`import UIKit` without SwiftUI) are not SwiftUI. |
| Jetpack Compose (Android) | `settings.gradle(.kts)` plus `androidx.compose` or the Compose compiler plugin in a Gradle file | A KMP project is reported as KMP, not Compose. |
| Flutter | `pubspec.yaml` with `sdk: flutter`; `lib/main.dart` | A Dart package without the Flutter SDK is not Flutter. |
| Ionic | `ionic.config.json`; `@ionic/angular`, `@ionic/react`, `@ionic/vue` deps | `capacitor.config.*` alone means Capacitor, not Ionic. Follow the detected framework variant. |
| KMP / Compose Multiplatform | `kotlin("multiplatform")`, `org.jetbrains.kotlin.multiplatform`, `org.jetbrains.compose` | Lighter coverage. |

Record `framework + major version + source of standards: official docs` in project memory.

## Harness lane

```
python ~/.guided/scripts/guided_run.py mobile --repo <dir>
```

Detects the stacks above and runs the checks the machine can run. Exit 0 on PASS or SKIP, 1 on FAIL. A missing toolchain (for example `xcodebuild` on Linux, or no Flutter SDK) reports SKIP with the reason; a SKIP is never a pass. It never installs a toolchain and never builds a store release. On Codex or DeepSeek Harness (dsh), run under `workspace-write` (shell allowed); a sandbox or approval block is SKIP with the host limit, same as other hosts.

| Stack | Checks (when the tool exists) |
|-------|-------------------------------|
| Expo / React Native | project `lint`/`typecheck` scripts, `npx tsc --noEmit` when `tsconfig.json` exists, `npm test` (Jest) |
| SwiftUI | `swift test` for `Package.swift`; `xcodebuild -list` for an Xcode project (macOS only) |
| Jetpack Compose | `./gradlew testDebugUnitTest lintDebug` (or `gradle`) |
| Flutter | `dart format --output=none --set-exit-if-changed .`, `flutter analyze`, `flutter test` |
| Ionic | project `lint`, `test.unit`/`test`, `build` scripts through npm |
| KMP | `./gradlew allTests` |

Device and simulator runs (XCUITest, Espresso, `integration_test`, Maestro, Detox, Appium) are not part of the lane. Run them only when a device or emulator is available, and report SKIP otherwise.

## Testing by stack

| Stack | Unit / component | UI / device flows | Browser |
|-------|------------------|-------------------|---------|
| Expo / React Native | Jest (`jest-expo` preset) + React Native Testing Library | Maestro (YAML flows, cross-platform); Detox for RN-specific grey-box flows | Expo web builds can use the Playwright rapid lane |
| SwiftUI | Swift Testing (`@Test`, `#expect`) or XCTest | XCUITest (`XCUIApplication`); Maestro | n/a |
| Jetpack Compose | JUnit (+ Kotlin coroutines test) | Compose UI tests (`createComposeRule`, semantics matchers); Espresso for View interop; Maestro | n/a |
| Flutter | `flutter test` (unit + widget tests); golden tests optional | `integration_test` package; Patrol or Maestro for device flows | Flutter web builds can use the Playwright rapid lane when semantics are enabled |
| Ionic | Framework unit tests (Jasmine/Karma or Vitest for Angular; Vitest/Jest + Testing Library for React/Vue); Ionic's own testing pages per framework | Appium or Maestro on native Capacitor builds | `ionic serve` web build in Playwright, desktop and mobile emulation |
| KMP | `./gradlew allTests` (commonTest) | Compose Multiplatform UI tests; Maestro | n/a |

Native device builds (APK/IPA on a simulator or device) need Appium, Maestro, XCUITest or Espresso. Playwright drives browsers only.

## Mobile-specific checks (every stack)

- **Offline / poor network** (offline): airplane mode or throttled network shows a clear error or cached state, and retries do not duplicate writes.
- **Permissions** (permissions): camera, location, notifications and similar are requested at the point of use with a rationale; denial leaves the app usable.
- **Back navigation:** Android system back and predictive back, iOS swipe-back, and in-app back return to the right screen without losing unsaved state silently.
- **Safe areas** (safe area): notches, status bar, home indicator and keyboard do not cover content or actions.
- **Orientation and size** (orientation): portrait and landscape (where supported), small phones, tablets, and split screen.
- **Accessibility:** screen readers (VoiceOver, TalkBack), Dynamic Type / font scaling, contrast, labels on icon buttons, touch targets of at least 44pt (iOS) or 48dp (Android).
- **Lifecycle:** background and foreground, process death restoring state, deep links.

## Release, signing and store builds

Recommend only; never run signing, upload or publish steps without an explicit ask, and never print or commit signing secrets.

- **Expo / React Native:** EAS Build (`eas.json` profiles: development, preview, production) and EAS Update for over-the-air JS updates within the same native runtime. Credentials live in EAS or CI secrets.
- **SwiftUI:** Xcode automatic or manual signing, provisioning profiles, archive then upload to App Store Connect / TestFlight. Keep team IDs and certificates out of the repo.
- **Jetpack Compose:** release build type with R8, upload key vs Play App Signing, Android App Bundle (`.aab`). `keystore` files and `key.properties` stay git-ignored.
- **Flutter:** `flutter build ipa` / `flutter build appbundle`; iOS signing follows Xcode, Android follows the Gradle signing config. Flavors for staging vs production.
- **Ionic:** `ionic capacitor build <platform>` produces the native projects; signing happens in Xcode or Gradle as for native apps. Live updates only through a service the project already uses.
