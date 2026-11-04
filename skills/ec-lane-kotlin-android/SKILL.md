---
name: ec-lane-kotlin-android
description: "[ec-lane] Conditional Android addendum for the Kotlin lane: SDK policy, AGP, Jetpack Compose, tests and screenshots, R8, baseline profiles, signing-key custody, reproducible APKs, and the permissions review. Load when: A Kotlin-lane repo builds an Android app or library.; Choosing compileSdk, targetSdk or minSdk, or moving the Android Gradle Plugin or the Compose BOM.; Adding Compose UI tests or screenshot tests, release shrinking, baseline profiles, signing, or a permission."
---

---
summary: "Conditional Android addendum for the Kotlin lane: SDK policy, AGP, Jetpack Compose, tests and screenshots, R8, baseline profiles, signing-key custody, reproducible APKs, and the permissions review."
read_when:
  - "A Kotlin-lane repo builds an Android app or library."
  - "Choosing compileSdk, targetSdk or minSdk, or moving the Android Gradle Plugin or the Compose BOM."
  - "Adding Compose UI tests or screenshot tests, release shrinking, baseline profiles, signing, or a permission."
type: "guide"
---

# Kotlin lane — Android and Jetpack Compose addendum

Load this addendum with the `kotlin` lane, never alone. Everything in the lane applies (supply chain, caches on `/data`, ktlint, file budgets); this file adds what an Android build needs. The addendum's config blocks replace the lane's blocks of the same name; the lane's wrapper properties and `scripts/check-budgets.sh` stay.

## Toolchain
- **Android Gradle Plugin (AGP):** 9.4.1. It needs Gradle 9.6 or newer and JDK 17 or newer (the lane uses 21), compiles against API levels up to 37, and uses build-tools 36.0.0. Kotlin 2.4.21 is tested with AGP up to 9.3.1; 9.4.1 is the first AGP that compiles against API 37, so the lane runs one minor version past Kotlin's tested AGP, and the Android proof below covers that combination.
- **Kotlin:** AGP 9 compiles Kotlin itself (built-in Kotlin), so don't apply `org.jetbrains.kotlin.android`. Its bundled Kotlin Gradle plugin is older; the root `buildscript` puts `kotlin-gradle-plugin` 2.4.21 on the classpath so the lane's Kotlin version is the one that runs.
- **Compose:** the Compose BOM 2026.09.00 (Compose UI 1.12.1), versionless Compose libraries under it, and the `org.jetbrains.kotlin.plugin.compose` compiler plugin at the Kotlin version.
- **SDK packages:** installed with `sdkmanager` (`platforms;android-37.0`, `build-tools;36.0.0`, `platform-tools`), which verifies their checksums. They sit outside Gradle's dependency verification, so `doctor` checks they are installed at those versions (`sdkmanager --list_installed`). `ANDROID_HOME` names the SDK; `local.properties` stays out of git.
- **Repositories:** `google()` is restricted to Google's groups with a content filter, so nothing else is looked up there.

## SDK policy
- **compileSdk:** the newest stable API level AGP supports (37 now). Raising it changes nothing at runtime; it only exposes the new APIs and lints.
- **targetSdk:** the highest API level the app has been checked on, against that level's behaviour changes, on a real device. Never below the Play floor when the app ships on Google Play (API 36 for new apps and updates since 2026-08-31). Raising targetSdk is a behaviour change: list the platform changes that apply and how each was checked (for example, enforced edge-to-edge drawing from API 35, predictive back and large-screen resizability from API 36).
- **minSdk:** never below 23, the floor of current AndroidX and Compose (the Macrobenchmark module needs 24; generating a baseline profile needs a device on API 33 or newer, or a rooted one on 28 or newer). An app for any device defaults to 26. An app for named devices sets the oldest of those devices' API level and records the devices in `docs/engineering.local.md`. APIs newer than minSdk sit behind `Build.VERSION.SDK_INT` checks, which Android Lint enforces (`NewApi`); AGSL `RuntimeShader`, for example, needs API 33.

## Jetpack Compose
- Screens are stateless composables that take state and emit events; a state holder (a `ViewModel` or a plain class) owns the state. That split keeps files inside the lane's budgets and makes every screen testable without a device.
- Every public composable takes `modifier: Modifier = Modifier` as its first optional parameter and applies it to its root.
- Keep state immutable (`@Immutable` data, read-only collections) so recomposition can skip. Read the compiler's stability reports (`composeCompiler { reportsDestination = layout.buildDirectory.dir("compose_compiler") }`) before reaching for `remember` workarounds; types from modules without the Compose compiler go in a `stabilityConfigurationFiles` file.
- Motion, haptics and shaders belong to the design system (`disciplines/design-system.md`); honour the system's reduce-motion setting.
- ktlint gets the Compose rules ruleset (`io.nlopez.compose.rules:ktlint`) on its classpath, and `.editorconfig` lets `@Composable` functions use PascalCase names.

## Tests
- **JVM modules:** JUnit 6 on the JUnit Platform, as in the lane.
- **Android modules:** JUnit 4. The AndroidX test stack (the Compose test rule, the Robolectric runner, Roborazzi's rule) is built on JUnit 4, so an Android module uses JUnit 4 alone instead of mixing engines.
- **Compose UI tests** run as local tests on Robolectric 4.17 with `createComposeRule()` from `androidx.compose.ui.test.junit4.v2` (the v1 rule is deprecated since Compose 1.12, and the lane's warnings-as-errors rejects it): they need no device and are part of `testDebugUnitTest`. Robolectric runs on the highest API level it supports, which can be below compileSdk (4.17 supports 36, on Java 21 only); `app/src/test/resources/robolectric.properties` pins it.
- **Robolectric's Android jar** comes through Gradle. By default Robolectric downloads `android-all-instrumented` itself at test time (about 200 MB into `~/.m2`), bypassing dependency locking, verification and the `/data` rule. The `robolectricRuntime` configuration resolves that jar like any dependency, and the tests run with `robolectric.offline=true` against it; a Robolectric upgrade moves `robolectric-android-all` with it, and a mismatch fails the tests instead of downloading.
- **Screenshot tests** use Roborazzi 1.76.0 on the same Robolectric runtime: one runtime for UI and screenshot tests, golden PNGs committed under `app/src/test/screenshots`, `recordRoborazziDebug` to write them and `verifyRoborazziDebug` as the gate. A changed golden is reviewed like code, by looking at the comparison image. With `@GraphicsMode(GraphicsMode.Mode.NATIVE)` on the test class, Robolectric renders AGSL `RuntimeShader`s in software, so shader screens get screenshot tests too. Alternatives as of 2026-11: Google's docs call the standalone Compose screenshot plugin no longer maintained (its successor needs AGP 9.5), and Paparazzi's last stable release (1.3.5) is from 2024.
- **Device tests** (`connectedDebugAndroidTest`) prove what the JVM can't: GPU rendering and its frame time (shaders included), touch and gesture latency, the IME, permission dialogs, the lifecycle, other apps. Installing on or driving a device is a device action that needs the operator's authorization; write the device checks down as a protocol and record what each run observed.

## Release build
- **R8:** `isMinifyEnabled` and `isShrinkResources` on for release. Keep rules (`proguard-rules.pro`) are owned code: each rule names the class or reflection it protects, and the release tests run against the minified APK. Archive `mapping.txt` with each release, outside git: an on-device app has no crash service, so traces are deobfuscated locally with `retrace` and that file.
- **Baseline profiles:** an app with a startup or frame budget ships one. The `androidx.baselineprofile` 1.5.0 plugin and a Macrobenchmark 1.5.0 module generate `app/src/main/baseline-prof.txt` on a device (a device action), and `androidx.profileinstaller` 1.4.1 installs it. Commit the generated rules; regenerate them when a startup path changes, and measure before and after with Macrobenchmark.
- **Provenance:** keep AGP's `vcsInfo` on: it records the commit in the APK (`META-INF/version-control-info.textproto`). It doesn't check the tree, so the release checklist does: release builds come from a clean tree at a tagged commit. Turn off `dependenciesInfo` for the APK, which is a block encrypted for Google Play that nobody else can verify; enable it for an app bundle only when the app ships on Play.
- **Native libraries** (MediaPipe, for example): Google Play requires 16 KB page alignment for apps targeting Android 15 and newer. Keep `.so` files uncompressed (AGP's default), restrict `abiFilters` to the ABIs you ship, check the release APK with `zipalign -c -P 16 -v 4`, and give the library's reflection and JNI entry points keep rules.
- **Model files** (`.task`, `.tflite`) ship inside the APK as assets with `noCompress`, with their SHA-256 committed next to them and checked in a test; an on-device-only app never downloads a model at runtime (`disciplines/ai-ml.md`).
- **App bundles:** Google Play takes an app bundle (`bundleRelease`), not an APK. `apksigner` doesn't sign bundles; sign the `.aab` with `jarsigner` using the upload key, and keep the APK path below for sideloaded installs.

## Signing-key custody
- The release keystore lives outside every git repository and outside the build directories, encrypted, with two tested backups. Its passwords come from a secrets manager at signing time (`apksigner --ks-pass env:<NAME>`), never from a file in the repo, a Gradle property, or the command line.
- Losing the key means installed apps can't be updated without uninstalling them and losing their data, so the backups and a recovery drill are part of the release checklist. An app on Google Play uses Play App Signing; the key kept here is then the upload key.
- Gradle never sees the release key: `assembleRelease` builds an unsigned APK, and `apksigner` from the pinned build-tools signs it afterwards. That keeps the key out of the Gradle daemon and the build cache and leaves an unsigned APK whose bytes can be compared between builds.
- Commit the SHA-256 digest of the signing certificate (`signing/release-cert.sha256`; it is public), and check every signed APK against it: `apksigner verify --print-certs` must print that digest.
- `.gitignore` covers `*.jks`, `*.keystore`, `keystore.properties` and `local.properties`. The debug key is per machine and never signs a release.

## Reproducible release APKs

Two builds of the same commit, with the same JDK, AGP and SDK, give byte-identical unsigned APKs. Check it before each release: build twice from clean clones in different directories, with `--no-build-cache` (a cache hit would make the comparison trivially equal), and compare the unsigned APKs with `cmp`; when they differ, `diffoscope` names the entries. AGP zeroes ZIP timestamps and fixes the entry order. In the lane's proof (AGP 9.4.1, one machine), the two unsigned APKs were identical, including the commit record and the compiled baseline profile (`assets/dexopt/baseline.prof` and `.profm`). Builds on different machines are not proven yet; F-Droid reports that the compiled profile can vary with the build machine, so record a difference confined to those two entries as a known variance with the AGP version that produced it. Any other difference is a defect.

## Permissions review

Every permission in the release APK is a reviewed choice. Libraries add permissions through manifest merging, so the review reads the built APK, not the source manifest:

- Commit the sorted list of the release APK's permissions as `app/permissions.txt`; the `permissions` gate fails on any difference, so a new permission, including one a library adds, is never silent. Even an app that declares none gets one: `androidx.core` adds `<applicationId>.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION`, a signature permission for its own receivers.
- Each entry has a one-line reason in `docs/engineering.local.md`, or is removed with `tools:node="remove"` in the app manifest.
- Runtime permissions (camera, microphone, location) are requested at the moment of use, with the feature degrading cleanly when denied. Prefer `<queries>` intent filters to `QUERY_ALL_PACKAGES` (on Google Play a launcher may use it only with a permission declaration), and the photo picker or the storage access framework to broad storage access.
- Review exported components (`android:exported`) the same way: an exported activity, service or rece

[projected skill truncated; read the full doc in engineering-core]
