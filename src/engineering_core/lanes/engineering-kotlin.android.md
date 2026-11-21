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
- Review exported components (`android:exported`) the same way: an exported activity, service or receiver is an entry point.
- An app that claims to work on-device only shows it here: `android.permission.INTERNET` is absent from `app/permissions.txt`. Backups are a data path too; declare `dataExtractionRules` (and `fullBackupContent` below API 31) on purpose.

## Android Lint
`lintRelease` runs with `warningsAsErrors` and `abortOnError`. It disables only the version-currency checks (`GradleDependency`, `AndroidGradlePluginVersion`, `NewerVersionAvailable`), which fail a green build as soon as upstream publishes; when to move a version is the dependency review's decision. A brownfield repo commits `lint-baseline.xml`, which may only shrink.

## Config blocks

**settings.gradle.kts:**
```kotlin
pluginManagement {
    repositories {
        google {
            content {
                includeGroupAndSubgroups("androidx")
                includeGroupAndSubgroups("com.android")
                includeGroupAndSubgroups("com.google")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode = RepositoriesMode.FAIL_ON_PROJECT_REPOS
    repositories {
        google {
            content {
                includeGroupAndSubgroups("androidx")
                includeGroupAndSubgroups("com.android")
                includeGroupAndSubgroups("com.google")
            }
        }
        mavenCentral()
    }
}

rootProject.name = "sample"
include(":app")

// Every module locks all its configurations strictly.
gradle.lifecycle.beforeProject {
    dependencyLocking {
        lockAllConfigurations()
        lockMode = LockMode.STRICT
    }
}

// Build outputs under GRADLE_BUILD_ROOT when it is set (the workstation puts it on /data), else ./build.
// Read it inside the action: the configuration cache can't serialize a captured script value.
gradle.lifecycle.beforeProject {
    val buildRoot = providers.environmentVariable("GRADLE_BUILD_ROOT").orNull
    if (!buildRoot.isNullOrBlank()) {
        layout.buildDirectory = file("$buildRoot/build${path.replace(':', '/')}")
    }
}
```

**gradle/libs.versions.toml:**
```toml
[versions]
activity-compose = "1.13.0"
agp = "9.4.1"
androidx-test-junit = "1.3.0"
compose-bom = "2026.09.00"
compose-rules = "0.6.8"
junit4 = "4.13.2"
kotlin = "2.4.21"
ktlint = "1.8.0"
robolectric = "4.17"
# The Android framework jar Robolectric 4.17 runs for API 36; it moves with the Robolectric version.
robolectric-android-all = "16-robolectric-13921718-i7"
roborazzi = "1.76.0"

[libraries]
activity-compose = { module = "androidx.activity:activity-compose", version.ref = "activity-compose" }
androidx-test-junit = { module = "androidx.test.ext:junit", version.ref = "androidx-test-junit" }
compose-bom = { module = "androidx.compose:compose-bom", version.ref = "compose-bom" }
compose-foundation = { module = "androidx.compose.foundation:foundation" }
compose-ui = { module = "androidx.compose.ui:ui" }
compose-ui-test-junit4 = { module = "androidx.compose.ui:ui-test-junit4" }
compose-ui-test-manifest = { module = "androidx.compose.ui:ui-test-manifest" }
compose-ui-tooling-preview = { module = "androidx.compose.ui:ui-tooling-preview" }
junit4 = { module = "junit:junit", version.ref = "junit4" }
kotlin-gradle-plugin = { module = "org.jetbrains.kotlin:kotlin-gradle-plugin", version.ref = "kotlin" }
ktlint-cli = { module = "com.pinterest.ktlint:ktlint-cli", version.ref = "ktlint" }
ktlint-compose-rules = { module = "io.nlopez.compose.rules:ktlint", version.ref = "compose-rules" }
robolectric = { module = "org.robolectric:robolectric", version.ref = "robolectric" }
robolectric-android-all = { module = "org.robolectric:android-all-instrumented", version.ref = "robolectric-android-all" }
roborazzi = { module = "io.github.takahirom.roborazzi:roborazzi", version.ref = "roborazzi" }
roborazzi-compose = { module = "io.github.takahirom.roborazzi:roborazzi-compose", version.ref = "roborazzi" }
roborazzi-junit-rule = { module = "io.github.takahirom.roborazzi:roborazzi-junit-rule", version.ref = "roborazzi" }

[plugins]
android-application = { id = "com.android.application", version.ref = "agp" }
kotlin-compose = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
roborazzi = { id = "io.github.takahirom.roborazzi", version.ref = "roborazzi" }
```

**build.gradle.kts:**
```kotlin
buildscript {
    dependencies {
        // AGP's built-in Kotlin runs this Kotlin Gradle plugin instead of the older one it bundles.
        classpath(libs.kotlin.gradle.plugin)
    }
}

plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.compose) apply false
    alias(libs.plugins.roborazzi) apply false
}

val ktlint = configurations.create("ktlint")

dependencies {
    ktlint(libs.ktlint.cli) {
        attributes { attribute(Bundling.BUNDLING_ATTRIBUTE, objects.named(Bundling.EXTERNAL)) }
    }
    ktlint(libs.ktlint.compose.rules)
}

val ktlintSources = listOf("**/src/**/*.kt", "**/*.kts", "!**/build/**")

tasks.register<JavaExec>("ktlintCheck") {
    group = "verification"
    description = "Checks Kotlin code style with the pinned ktlint and the Compose rules."
    classpath = ktlint
    mainClass = "com.pinterest.ktlint.Main"
    args(ktlintSources)
}

tasks.register<JavaExec>("ktlintFormat") {
    group = "formatting"
    description = "Rewrites Kotlin sources in the ktlint style."
    classpath = ktlint
    mainClass = "com.pinterest.ktlint.Main"
    jvmArgs("--add-opens=java.base/java.lang=ALL-UNNAMED")
    args(listOf("--format") + ktlintSources)
}
```

**app/build.gradle.kts:**
```kotlin
plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.roborazzi)
}

val robolectricRuntime = configurations.create("robolectricRuntime") { isTransitive = false }
val robolectricJars = layout.buildDirectory.dir("robolectric-jars")
val syncRobolectricJars =
    tasks.register<Sync>("syncRobolectricJars") {
        from(robolectricRuntime)
        into(robolectricJars)
    }

android {
    namespace = "com.example.sample"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.example.sample"
        minSdk = 26
        targetSdk = 37 // only once the app has been checked on an API 37 device
        versionCode = 1
        versionName = "0.1.0"
    }

    buildTypes {
        release {
            // Unsigned: apksigner signs the APK after the build, outside Gradle.
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }

    dependenciesInfo {
        includeInApk = false
        includeInBundle = false
    }

    buildFeatures {
        compose = true
    }

    lint {
        warningsAsErrors = true
        abortOnError = true
        disable += setOf("GradleDependency", "AndroidGradlePluginVersion", "NewerVersionAvailable")
    }

    testOptions {
        unitTests {
            isIncludeAndroidResources = true
            all {
                // Robolectric reaches into java.base internals that Java 21 doesn't export by default.
                it.jvmArgs("--add-exports=java.base/jdk.internal.access=ALL-UNNAMED")
                // Offline: the framework jar comes from Gradle (locked and verified), not Robolectric's own download.
                it.dependsOn(syncRobolectricJars)
                it.systemProperty("robolectric.offline", "true")
                it.systemProperty("robolectric.dependency.dir", robolectricJars.get().asFile.path)
            }
        }
    }
}

kotlin {
    jvmToolchain(21)
    compilerOptions {
        allWarningsAsErrors = true
    }
}

roborazzi {
    outputDir = file("src/test/screenshots")
}

dependencies {
    implementation(platform(libs.compose.bom))
    implementation(libs.activity.compose)
    implementation(libs.compose.foundation)
    implementation(libs.compose.ui)
    implementation(libs.compose.ui.tooling.preview)

    testImplementation(platform(libs.compose.bom))
    testImplementation(libs.androidx.test.junit)
    testImplementation(libs.compose.ui.test.junit4)
    testImplementation(libs.junit4)
    testImplementation(libs.robolectric)
    testImplementation(libs.roborazzi)
    testImplementation(libs.roborazzi.compose)
    testImplementation(libs.roborazzi.junit.rule)
    debugImplementation(libs.compose.ui.test.manifest)
    robolectricRuntime(libs.robolectric.android.all)
}
```

**gradle.properties:**
```properties
org.gradle.caching=true
org.gradle.configuration-cache=true
org.gradle.java.installations.auto-download=false
org.gradle.jvmargs=-Xmx4g
org.gradle.kotlin.dsl.allWarningsAsErrors=true
kotlin.code.style=official
```

**.editorconfig:**
```ini
root = true

[*.{kt,kts}]
ktlint_code_style = ktlint_official
ktlint_function_naming_ignore_when_annotated_with = Composable
```

**app/src/test/resources/robolectric.properties:**
```properties
sdk=36
```

**app/proguard-rules.pro:**
```text
# Each keep rule names the class or the reflection it protects.
```

## Quality gates

These add to the lane's gates (toolchain, wrapper, supply-chain, budget). The `permissions` gate reads the unsigned release APK, under `app/build/` or, when the build root is relocated, under `$GRADLE_BUILD_ROOT/build/app/`; run it after `build`.

**Android quality gates:**
```bash
# fmt
./gradlew --quiet --dependency-verification strict ktlintCheck
# test
./gradlew --quiet --dependency-verification strict testDebugUnitTest
# screenshots
./gradlew --quiet --dependency-verification strict verifyRoborazziDebug
# lint
./gradlew --quiet --dependency-verification strict lintRelease
# build
./gradlew --quiet --dependency-verification strict assembleRelease
# permissions
out=${GRADLE_BUILD_ROOT:+$GRADLE_BUILD_ROOT/build/app}; "$ANDROID_HOME/build-tools/36.0.0/aapt2" dump permissions "${out:-app/build}/outputs/apk/release/app-release-unsigned.apk" | sed -n "s/^uses-permission: name='\([^']*\)'.*/\1/p" | sort | diff -u app/permissions.txt -
```

Signing and the reproducibility check are release steps, not gates on every change:

```bash
# sign the unsigned APK outside Gradle; the password comes from the secrets manager
out=${GRADLE_BUILD_ROOT:+$GRADLE_BUILD_ROOT/build/app}
"$ANDROID_HOME/build-tools/36.0.0/apksigner" sign --ks "$RELEASE_KEYSTORE" --ks-pass env:RELEASE_KEYSTORE_PASSWORD \
  --out app-release.apk "${out:-app/build}/outputs/apk/release/app-release-unsigned.apk"
# the signed APK carries the committed certificate
"$ANDROID_HOME/build-tools/36.0.0/apksigner" verify --print-certs app-release.apk | grep -F "SHA-256 digest: $(cat signing/release-cert.sha256)"
```

Regenerate the lock state and the verification metadata with the gate tasks themselves, not with a task that resolves every configuration: AGP has resolvable configurations that are ambiguous outside its own tasks, so a blanket `resolveAll` fails. Commit every lockfile it writes: `gradle.lockfile` and `app/gradle.lockfile` for the projects, and `settings-gradle.lockfile`, which locks the settings' own configurations (here only the version catalog's, recorded as empty; it isn't the buildscript classpath):

```bash
./gradlew --write-locks --write-verification-metadata sha256 ktlintCheck testDebugUnitTest verifyRoborazziDebug lintRelease assembleRelease
```

Gradle still writes its configuration problems report to `./build/reports/problems/` when the build root is relocated. It is a few kilobytes and `build/` is ignored, so leave it.

### What the proof covers

These blocks and gates ran on a sample app (one Compose screen with an AGSL shader, a Compose UI test, a Roborazzi screenshot) for engineering-core AK8300, on JDK 21.0.13, with caches and outputs on `/data` through heavy-job:

- every gate above and the lane's `toolchain`, `wrapper`, `supply-chain` and `budget` gates passed;
- the gates rejected a changed pixel (`screenshots`), an added `CAMERA` permission (`permissions`), an API-33 call without a version check (`lint`, `NewApi`), and a mutable composable parameter (`fmt`, `compose:mutable-params-check`, which shows the Compose ruleset is loaded);
- two clean builds gave byte-identical unsigned APKs, and `apksigner` signed one outside Gradle and verified it against its certificate digest.

The Android blocks are not yet in `scripts/lane-conformance.py`, because every release machine would first need an Android SDK. Device behaviour (GPU timing, gestures, the IME, other apps) is outside this proof; the first consuming app's device protocol covers it.
