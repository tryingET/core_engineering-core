---
name: ec-lane-kotlin-justfile
description: "[ec-lane] Kotlin lane standardized Justfile addendum. Load when: A repo using the Kotlin lane is missing, establishing, or reconciling the standardized Justfile surface.; Standard targets are absent, drifting, or need lane-specific command mapping."
---

---
summary: "Kotlin lane standardized Justfile addendum."
read_when:
  - "A repo using the Kotlin lane is missing, establishing, or reconciling the standardized Justfile surface."
  - "Standard targets are absent, drifting, or need lane-specific command mapping."
type: "guide"
---

# Kotlin lane — standardized Justfile addendum

Read this addendum only when a repo using the Kotlin lane is missing the standardized Justfile surface, the standard targets are absent/drifting, or you are explicitly establishing/reconciling `Justfile` behavior.

Use this addendum with `disciplines/validation.md` and the repo's applicable standardized Justfile contract.

## Mapping rule

Standardize the outer `just` command names while keeping the implementation thin and Gradle-native: every recipe calls `./gradlew` (never an ambient `gradle`), so the wrapper's pinned, checksum-verified distribution runs.

The mappings below show `./gradlew` with the Gradle task names. On the workstation, recipes for builds that run under heavy-job call the repo's environment script (for example `scripts/gradle.sh`, from the lane's **Caches and build outputs** section) with the same arguments instead: it puts caches and outputs on `/data`, points the JVMs at `TMPDIR`, and turns the daemon off. It needs `TMPDIR` set, so interactive recipes outside heavy-job call `./gradlew` with `GRADLE_USER_HOME` and `GRADLE_BUILD_ROOT` exported in the shell. The Justfile stays a list of task names.

## Recommended target mappings

- `just help`
  - prefer: `just --list`
- `just dev`
  - include only when the repo has a meaningful long-running loop, for example `./gradlew --continuous test` or `./gradlew run` for a JVM application
  - an Android app has no host dev loop: installing on a device is a device action that needs the operator's authorization, so it is not a `dev` recipe
- `just test`
  - prefer: `./gradlew --dependency-verification strict test`
  - Android: `./gradlew --dependency-verification strict testDebugUnitTest` (local JVM tests, including Robolectric-hosted Compose UI and screenshot tests)
- `just check`
  - prefer the repo's existing fast validation gate when present
  - common fallback: `./gradlew --dependency-verification strict check`
  - Android: `./gradlew --dependency-verification strict ktlintCheck testDebugUnitTest verifyRoborazziDebug` (`check` alone skips the root `ktlintCheck` and the screenshot gate)
- `just build`
  - prefer: `./gradlew --dependency-verification strict build`
  - Android: `./gradlew --dependency-verification strict assembleRelease` (an unsigned release APK; signing is a separate step, see `engineering-kotlin.android.md`)
- `just lint`
  - prefer: `./gradlew --dependency-verification strict ktlintCheck`
  - Android: `./gradlew --dependency-verification strict ktlintCheck lintRelease` (Android Lint, with warnings as errors)
- `just fmt`
  - prefer: `./gradlew ktlintFormat`
- `just ci`
  - prefer the repo's canonical full local validation/CI wrapper when present
  - fallback: run the lane's **Quality gates** in order (toolchain, wrapper, supply-chain, budget, fmt, test, build); Android repos add the addendum's gates
- `just doctor`
  - prefer an existing repo-local environment/runtime sanity command when present
  - fallback: the lane's `toolchain` and `wrapper` gates, plus `echo "$GRADLE_USER_HOME"` so a cache that fell back to `~/.gradle` on `/home` is visible
- `just locks`
  - optional; regenerates the dependency lock state and verification metadata after a dependency change: `./gradlew --write-locks --write-verification-metadata sha256 resolveAll build` for a JVM repo, or the Android gate tasks for an Android repo (the addendum lists them; AGP's configurations can't be resolved wholesale). Review the diff before committing; regeneration is not review.

## Optional repo-loop-validation-v1 mappings

Kotlin repos that participate in agent/prompt orchestration loops may adopt `repo-loop-validation-v1` as thin `just loop-*` recipes that delegate to Gradle tasks or repo-local wrappers.

Recommended Kotlin mappings:

- `loop-doctor`
  - prefer a non-failing diagnostic that reports JDK, Gradle wrapper and Kotlin versions, `GRADLE_USER_HOME`, the build-output root, dirty tree, task-scope binding, and known blockers
- `loop-verify-fast`
  - prefer the fastest truthful focused gate, such as `./gradlew :<module>:test` for the touched module or an existing `just check`
- `loop-impact-plan`
  - prefer a repo-local changed-file classifier that maps modules, `gradle/libs.versions.toml`, `*.gradle.kts`, lockfiles, `gradle/verification-metadata.xml`, the wrapper, golden screenshots, and docs to bounded/expanded/wide checks; any build-logic or dependency file is at least expanded impact
- `loop-impact-run`
  - prefer the bounded/expanded checks named by the plan, usually module-local `test` and `ktlintCheck`
- `loop-impact-wide`
  - prefer `just ci` or the repo's full local validation wrapper when wide impact is accepted
- `loop-landing-check`
  - prefer the repo-declared pre-commit/pre-push readiness gate, including the lock and verification-metadata review evidence the lane requires for dependency changes

Shared loop semantics and authority boundaries live in `disciplines/validation.md`; this section only maps lane-specific implementation choices.

## Omission rule

Do not invent fake `dev` behavior for libraries or Android apps that have no host-side long-running loop, and do not add `install`/`run-on-device` recipes that act on a device without the operator's authorization.

## Minimal-churn rule

Prefer thin wrappers around:
- `./gradlew` tasks
- the repo's Gradle environment script
- existing repo-local validation scripts

Do not hide substantial workflow logic in the `Justfile`; build logic belongs in Gradle, environment placement in the repo script.
