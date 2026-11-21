---
summary: "Kotlin engineering lane: Gradle supply chain, caches and build outputs, JVM tests, formatting, and file budgets."
read_when:
  - "Working in a repo or package whose selected engineering-core lane is kotlin."
  - "Choosing Kotlin/Gradle tooling, dependency locking and verification, command surfaces, or validation."
  - "Reviewing a change to a version catalog, Gradle build script, lockfile, verification metadata, or the Gradle wrapper."
type: "guide"
---

# Kotlin lane — Gradle builds, JVM libraries, and the base for Android apps

Use this lane when Kotlin is the implementation language. It owns what every Kotlin repo shares: the Gradle supply chain, where caches and build outputs live, JVM tests, formatting, and file budgets. Android apps add the `kotlin-android` addendum (`engineering-kotlin.android.md`) for the SDK policy, Jetpack Compose, R8, baseline profiles, signing, reproducible APKs and permissions.

## Baseline toolchain
- **JDK:** 21, an installed Temurin build, for Gradle, compilation and tests. Robolectric needs Java 21 to run Android API 35 and newer, so Android repos can't stay on 17, and one JDK for every Kotlin repo keeps the lane simple. Gradle's toolchain auto-download stays off, so a build never fetches a JDK on its own.
- **Build:** Gradle 9.7.1 through the committed wrapper (`gradlew`, `gradle/wrapper/gradle-wrapper.jar`, and `gradle-wrapper.properties` with `distributionSha256Sum`). Never run an ambient `gradle`.
- **Language:** Kotlin 2.4.21, the `org.jetbrains.kotlin.*` plugins at that version; compiler warnings are errors.
- **Dependencies:** one version catalog (`gradle/libs.versions.toml`), locking of every project configuration in strict mode (`gradle.lockfile`), and SHA-256 dependency verification (`gradle/verification-metadata.xml`) for everything Gradle downloads, plugins included.
- **Format:** ktlint 1.8.0, run as a pinned, locked and verified Gradle `JavaExec` task (`ktlintCheck`, `ktlintFormat`).
- **Testing:** JUnit 6.1.3 (Jupiter) on the JUnit Platform for JVM modules.

The pins fit together: Kotlin 2.4.21 is tested with the Gradle 9.7 line (9.7.0; 9.7.1 is its patch release), and the Android Gradle Plugin the addendum pins (9.4.1) needs Gradle 9.6 or newer. Move Gradle past the 9.7 line only with a Kotlin release that supports it.

## Applicable cross-language disciplines

Load disciplines when the concern applies:

- `validation` and `testing` for command tiers, test forms, and evidence.
- `dependency-governance` and `security-privacy` for the catalog, locks, verification metadata, plugins, secrets, and signing keys.
- `release-package` for versioned artifacts, APKs, changelogs, provenance, and rollback.
- `performance` for startup, frame, memory, and build-time budgets.
- `design-system` and `accessibility` for Compose UI.
- `local-first-data` for on-device storage, migrations, and sync.
- `observability` for runtime evidence and logs.
- `ai-ml` when the app runs on-device inference (for example MediaPipe).
- `domain-modeling` and `design-patterns` for state machines, sealed hierarchies, and boundaries.
- `documentation` for docs authority and generated artifacts.

## Kotlin defaults
- `val` and read-only collection types by default; mutation stays inside the owner of the state.
- Model closed sets of states and results as `sealed interface` hierarchies and handle them with exhaustive `when`.
- No `!!` in production code. Parse at boundaries into types that can't hold invalid values.
- Structured concurrency: every coroutine belongs to a scope with a lifecycle; never `GlobalScope`. Test coroutines with `kotlinx-coroutines-test` (`runTest`), not real delays.
- Library modules turn on `explicitApi()`, so nothing becomes public by accident.

## Gradle supply chain

Gradle runs code from the wrapper, every plugin, and every build script at build time, so the build itself is supply chain. Each layer is pinned and checked:

1. **Wrapper.** `distributionSha256Sum` pins the Gradle distribution; the wrapper refuses a download with another checksum. The `wrapper` gate also checks the committed `gradle-wrapper.jar` against the checksum Gradle publishes for the release, and in GitHub CI run `gradle/actions/wrapper-validation` pinned to a commit (v6.4.0 is `3f5f9adaf7d9fecd50b5935e54106014257a94e6`). To move Gradle, read the checksum from `https://services.gradle.org/distributions/gradle-<v>-bin.zip.sha256`, compare it with `https://gradle.org/release-checksums/`, and run `./gradlew wrapper --gradle-version <v> --gradle-distribution-sha256-sum <sha>` twice: the first run writes the jar of the Gradle that runs it, the second the new release's.
2. **Repositories.** Declared once in `settings.gradle.kts`; `RepositoriesMode.FAIL_ON_PROJECT_REPOS` refuses a repository added in a module. A repository that should serve only some groups gets a content filter (the Android addendum restricts `google()` to Google's groups), so a same-named artifact on another repository is never used.
3. **Version catalog.** Every version lives in `gradle/libs.versions.toml`; build scripts name catalog entries, never version strings. No dynamic versions (`+`, `latest.release`, ranges): locking would make them reproducible, but the version would no longer be a reviewed choice.
4. **Locking.** `dependencyLocking { lockAllConfigurations(); lockMode = LockMode.STRICT }` in every project. Strict mode fails when a configuration has no lock state, and any resolution that differs from the lock fails the build. Update with `./gradlew --write-locks resolveAll` (everything) or `--update-locks <group>:<name>` (one module). Don't lock the buildscript classpath: there, strict lock constraints resolve Kotlin Multiplatform plugin dependencies differently from the run that wrote them, so every later build fails. Example: with Roborazzi 1.76.0 the locked plugin classpath gains `junit:junit`, which the written lock state lacks. Exact plugin versions in the catalog and the verification metadata pin the plugin classpath instead.
5. **Verification.** `gradle/verification-metadata.xml` holds a SHA-256 for every artifact and POM the build resolves, plugins included.
   - Every gate passes `--dependency-verification strict`, so `org.gradle.dependency.verification=lenient` or `off` in some `gradle.properties` can't weaken a gate.
   - Gradle silently verifies nothing when the metadata file is absent, so the `supply-chain` gate fails when the file is missing or stops verifying (`<verify-metadata>false</verify-metadata>`), and when the root lockfile is missing.
   - Regenerate with `./gradlew --write-verification-metadata sha256 --write-locks resolveAll build`.
   - IDE downloads of `-sources.jar` and `-javadoc.jar` need `<trust file=".*-(sources|javadoc)[.]jar" regex="true"/>` under `<trusted-artifacts>`, not a weaker mode.
   - Add `pgp` (with `gradle/verification-keyring.keys` committed) only when the repo also wants publisher identity; SHA-256 alone pins what was reviewed.
6. **Release age.** Gradle has no release-age quarantine. Adopt a release only when it is at least two weeks old, and say so in the review.

### Review rule for dependency changes

A change to any of these files is a dependency change: `gradle/libs.versions.toml`, `settings.gradle.kts`, any `build.gradle.kts` or build-logic source, `gradle.properties`, `*.lockfile`, `gradle/verification-metadata.xml`, and `gradle/wrapper/*`. Its review evidence records:

- the lockfile diff: each added or changed coordinate, and whether it is runtime, test, or build classpath;
- the verification-metadata diff: every new `<component>` matches a lockfile change. A changed checksum for an unchanged version is a stop: the artifact was republished or tampered with;
- new transitive modules, from `./gradlew dependencies --configuration runtimeClasspath` (Android: `./gradlew :app:dependencies --configuration releaseRuntimeClasspath`) and, for plugins, `./gradlew buildEnvironment`, each with its job, license, and maintainer check from `disciplines/dependency-governance.md`;
- scanner coverage. dep-viz does not read Gradle (its documented scan surfaces are npm/PNPM/Yarn/Bun, Go, Python, Rust and Clojure), so a dep-viz scan of a Gradle repo proves nothing: record `dep-viz: not covered (Gradle)` and the review above as the stand-in, never `clean`. A scanner that does read `gradle.lockfile`, such as OSV-Scanner, may add vulnerability evidence when the repo pins it.

Regenerating the lock state and verification metadata is mechanical; reading the diff is the review.

## Caches and build outputs

Gradle writes gigabytes: distributions, the module cache, the build cache and transforms under `GRADLE_USER_HOME` (default `~/.gradle`), and outputs under each module's `build/`. On the ai-society workstation `/home` is nearly full and `/tmp` is off limits for builds and caches, so:

- `GRADLE_USER_HOME` points at a persistent cache on `/data` (for example `/data/agnt/cache/gradle-home`), never inside a heavy-job run directory, which is deleted when the run ends.
- Build outputs go under `GRADLE_BUILD_ROOT`, one directory per checkout (worktrees of the same repo must not share one). The `settings.gradle.kts` block below relocates every module's build directory there when the variable is set; without it, outputs stay in `./build` as usual, which keeps CI and other machines unchanged.
- The JVM ignores `TMPDIR`: `java.io.tmpdir` defaults to `/tmp`. Pass `-Djava.io.tmpdir="$TMPDIR"` through `JAVA_TOOL_OPTIONS`, which reaches the Gradle client, the daemon, the Kotlin compiler and test JVMs.
- A Gradle daemon outlives the command that started it and keeps the temp directory it was started with. Under heavy-job, whose `TMPDIR` is removed after the run, use `--no-daemon` and compile Kotlin in-process.
- The project cache (`.gradle/`) and the Kotlin session directory (`.kotlin/`) move next to the outputs, and both are in `.gitignore` anyway.

Multi-GiB builds run through the heavy-job runner with a repo script that sets all of this:

```bash
AI_SOCIETY_SCRATCH_ROOT=/data/ai-society-scratch heavy-job run --label <repo>-gradle --task <task-id> -- scripts/gradle.sh build
```

**scripts/gradle.sh (workstation example):**
```bash
#!/usr/bin/env bash
# ./gradlew with caches and outputs on /data and JVM temp files under TMPDIR.
set -euo pipefail
repo=$(git rev-parse --show-toplevel)
: "${GRADLE_USER_HOME:=/data/agnt/cache/gradle-home}"
: "${GRADLE_BUILD_ROOT:=/data/agnt/cache/gradle-build/$(basename "$repo")}"
export GRADLE_USER_HOME GRADLE_BUILD_ROOT
export JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=${TMPDIR:?set TMPDIR (heavy-job does)} ${JAVA_TOOL_OPTIONS:-}"
cd "$repo"
exec ./gradlew --no-daemon --project-cache-dir "$GRADLE_BUILD_ROOT/.gradle" \
  -Pkotlin.project.persistent.dir="$GRADLE_BUILD_ROOT/.kotlin" \
  -Pkotlin.compiler.execution.strategy=in-process "$@"
```

## File budgets

The workspace readability budgets apply per file: production Kotlin and build scripts at most 500 lines and 50 KB, tests (`src/test`, `src/androidTest`, and other `src/*Test` source sets) at most 1000 lines and 80 KB. Generated code under build directories doesn't count. The `budget` gate checks them; a brownfield repo that starts over budget records a ratchet in `docs/engineering.local.md` (the files and their current sizes, which may only shrink) instead of raising the limits. Compose screens hit the code budget first: split them into stateless composables and a state holder.

## Lint and format: ktlint, not detekt

- **ktlint** is the formatter and style check: one pinned tool with a check mode (`ktlintCheck`) and a fixer (`ktlintFormat`), implementing the official Kotlin coding conventions (`ktlint_official`). It runs as a `JavaExec` task over a dedicated `ktlint` configuration, so the tool is locked and verified like any other dependency and no third-party Gradle plugin enters the build classpath. The ktlint-gradle and kotlinter plugins do the same job with one more trust root.
- **The compiler** catches the rest of the warnings: `allWarningsAsErrors = true`.
- **Android Lint** covers Android and Compose correctness in the addendum.
- **detekt** is not adopted. Its stable 1.23.8 embeds the Kotlin 2.0.21 compiler and can't be relied on to analyze Kotlin 2.4 code, and detekt 2, the line built for Kotlin 2.4, is still alpha. Revisit when detekt 2 is stable, and only for a concrete gap (complexity limits, for example) that ktlint, the compiler and Android Lint leave.

## Command baseline

`./gradlew ktlintFormat` is the fixer. The gates below fail instead of rewriting. The config blocks are the smallest JVM project that passes them; For an Android repo, the addendum's same-named blocks replace these; the wrapper properties and `scripts/check-budgets.sh` stay.

**gradle/wrapper/gradle-wrapper.properties:**
```properties
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionSha256Sum=acd53f1edaf02f1a8ff99879f8a34b302661a057d9b063ae9e35b552f804d20a
distributionUrl=https\://services.gradle.org/distributions/gradle-9.7.1-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
```

**settings.gradle.kts:**
```kotlin
pluginManagement {
    repositories {
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode = RepositoriesMode.FAIL_ON_PROJECT_REPOS
    repositories {
        mavenCentral()
    }
}

rootProject.name = "calc"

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
junit = "6.1.3"
kotlin = "2.4.21"
ktlint = "1.8.0"

[libraries]
junit-bom = { module = "org.junit:junit-bom", version.ref = "junit" }
junit-jupiter = { module = "org.junit.jupiter:junit-jupiter" }
junit-platform-launcher = { module = "org.junit.platform:junit-platform-launcher" }
ktlint-cli = { module = "com.pinterest.ktlint:ktlint-cli", version.ref = "ktlint" }

[plugins]
kotlin-jvm = { id = "org.jetbrains.kotlin.jvm", version.ref = "kotlin" }
```

**build.gradle.kts:**
```kotlin
plugins {
    alias(libs.plugins.kotlin.jvm)
}

dependencyLocking {
    lockAllConfigurations()
    lockMode = LockMode.STRICT
}

kotlin {
    jvmToolchain(21)
    compilerOptions {
        allWarningsAsErrors = true
    }
}

val ktlint = configurations.create("ktlint")

dependencies {
    testImplementation(platform(libs.junit.bom))
    testImplementation(libs.junit.jupiter)
    testRuntimeOnly(libs.junit.platform.launcher)
    ktlint(libs.ktlint.cli) {
        attributes { attribute(Bundling.BUNDLING_ATTRIBUTE, objects.named(Bundling.EXTERNAL)) }
    }
}

tasks.test {
    useJUnitPlatform()
}

val ktlintCheck =
    tasks.register<JavaExec>("ktlintCheck") {
        group = "verification"
        description = "Checks Kotlin code style with the pinned ktlint."
        classpath = ktlint
        mainClass = "com.pinterest.ktlint.Main"
        args("src/**/*.kt", "*.kts")
    }

tasks.check {
    dependsOn(ktlintCheck)
}

tasks.register<JavaExec>("ktlintFormat") {
    group = "formatting"
    description = "Rewrites Kotlin sources in the ktlint style."
    classpath = ktlint
    mainClass = "com.pinterest.ktlint.Main"
    jvmArgs("--add-opens=java.base/java.lang=ALL-UNNAMED")
    args("--format", "src/**/*.kt", "*.kts")
}

// Resolves every configuration, so --write-locks and --write-verification-metadata see them all.
tasks.register("resolveAll") {
    val resolvable = configurations.filter { it.isCanBeResolved }.map { it.incoming.files }
    notCompatibleWithConfigurationCache("resolves configurations at execution time")
    doLast { resolvable.forEach { it.files } }
}
```

**gradle.properties:**
```properties
org.gradle.caching=true
org.gradle.configuration-cache=true
org.gradle.java.installations.auto-download=false
org.gradle.kotlin.dsl.allWarningsAsErrors=true
org.gradle.warning.mode=fail
kotlin.code.style=official
```

**.editorconfig:**
```ini
root = true

[*.{kt,kts}]
ktlint_code_style = ktlint_official
```

**scripts/check-budgets.sh:**
```bash
#!/usr/bin/env bash
# Workspace readability budgets: code 500 lines / 50 KB per file, tests 1000 lines / 80 KB.
set -euo pipefail
status=0
while IFS= read -r -d '' file; do
  case "$file" in
    */src/test/* | */src/androidTest/* | */src/*Test/*) max_lines=1000 max_bytes=81920 ;;
    *) max_lines=500 max_bytes=51200 ;;
  esac
  lines=$(wc -l <"$file")
  bytes=$(wc -c <"$file")
  if [ "$lines" -gt "$max_lines" ] || [ "$bytes" -gt "$max_bytes" ]; then
    echo "budget exceeded: $file has $lines lines and $bytes bytes (limit $max_lines lines, $max_bytes bytes)" >&2
    status=1
  fi
done < <(find . \( -name build -o -name .gradle -o -name .kotlin \) -prune -o \( -name '*.kt' -o -name '*.kts' \) -type f -print0)
exit "$status"
```

Commit `gradlew`, `gradlew.bat`, `gradle/wrapper/gradle-wrapper.jar`, every lockfile Gradle writes (`gradle.lockfile`, per-module `gradle.lockfile`, `settings-gradle.lockfile`) and `gradle/verification-metadata.xml`; generate them with the commands in **Gradle supply chain**, never by hand. Ignore `build/`, `.gradle/`, `.kotlin/` and `local.properties`.

**Quality gates:**
```bash
# toolchain
java -version 2>&1 | grep -E 'version "21\.' && ./gradlew --version | grep -x 'Gradle 9.7.1'
# wrapper
echo '7a9ce74cff467ca1bf60a4fcd9f05185acceda4d0f382434d393e17864262c5d  gradle/wrapper/gradle-wrapper.jar' | sha256sum -c - && test "$(grep '^distributionSha256Sum=' gradle/wrapper/gradle-wrapper.properties)" = 'distributionSha256Sum=acd53f1edaf02f1a8ff99879f8a34b302661a057d9b063ae9e35b552f804d20a' || { echo 'the wrapper does not match the pinned Gradle 9.7.1' >&2; false; }
# supply-chain
grep -qF '<verify-metadata>true</verify-metadata>' gradle/verification-metadata.xml && test -f gradle.lockfile || { echo 'dependency verification or lock state is missing' >&2; false; }
# budget
bash scripts/check-budgets.sh
# fmt
./gradlew --quiet --dependency-verification strict ktlintCheck
# test
./gradlew --quiet --dependency-verification strict test
# build
./gradlew --quiet --dependency-verification strict build
```

`scripts/lane-conformance.py kotlin` runs these gates on a fixture project at every engineering-core release, with eleven probes that each gate must reject: an unformatted file, a compiler warning, a failing test, a file over budget, a deprecated Gradle Kotlin DSL delegate, a new dependency and a version bump that bypass the lock state, an artifact missing from the verification metadata (with `lenient` set in `gradle.properties`), verification turned off, a tampered wrapper jar, and a changed distribution checksum.

## Fit with 6E → CLARITY
- Pinned, verified inputs and locked resolution make every build reviewable and repeatable; small modules and file budgets keep slices reversible.

## Conditionally loaded addenda

### Android addendum

Read `engineering-kotlin.android.md` when the repo builds an Android app or library: SDK levels, the Android Gradle Plugin, Jetpack Compose, Compose UI and screenshot tests, R8, baseline profiles, signing-key custody, reproducible APKs, and the permissions review.

### Justfile addendum

Read the lane-specific Justfile addendum only when:
- `Justfile` is missing
- the standardized targets are absent or drifting
- you are explicitly establishing or reconciling the repo-local `Justfile`

Otherwise, do not load the addendum by default.

Companion doc:
- `engineering-kotlin.justfile.md`
