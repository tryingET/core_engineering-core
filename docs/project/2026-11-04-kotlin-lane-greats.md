---
summary: "Many-of-the-Greats adjudication for the kotlin lane and kotlin-android addendum: the open questions, the rulings, and what the AK8300 proof refuted."
read_when:
  - "Changing engineering-kotlin.md or engineering-kotlin.android.md, or moving one of their pins."
  - "Asking why the lane uses ktlint and not detekt, JDK 21, no buildscript locks, or signing outside Gradle."
type: "decision"
---

# Kotlin lane adjudication (AK8300)

## QUESTION

The operator asked for a Kotlin/Android lane with Jetpack Compose in the style of the existing lanes (2026-11-04). The first consumer is `softwareco/owned/membrane`: a home-screen app with AGSL shaders and on-device MediaPipe. Seven questions had more than one defensible answer:

1. Lint and format: ktlint, detekt, or both?
2. Which JDK: 17 (installed, AGP's minimum, the daily-capture precedent) or 21?
3. Lock the buildscript (plugin) classpath too, or only project configurations?
4. Sign release APKs inside Gradle (a `signingConfig`) or afterwards with `apksigner`?
5. Screenshot tests: Roborazzi, Paparazzi, or Google's Compose screenshot plugin?
6. Prove the Android addendum at every release now, or once now and per release later?
7. Infer the lane from Gradle files, or require an explicit selection?

## MODE 1 — MANY OF THE GREATS

### School 1: Supply-chain minimalism (Thompson, "Reflections on Trusting Trust")
- Core claim: every tool that runs during the build is part of the product's trust base. Fewer trust roots beat more features.
- Sees what others miss: a Gradle plugin is code with full build access; a signing key in the daemon is a key in every build cache entry.

### School 2: Proof over assertion (Deming, Hamilton)
- Core claim: a claim in a lane is true only once something has run it and seen it fail when it should.
- Sees what others miss: lane prose about Android rots silently, because nothing executes it.

### School 3: Test what you ship (Beck, Feathers)
- Core claim: tests run against the platform version the product targets, or they test a fiction.
- Sees what others miss: a green Robolectric suite on an API the device doesn't run proves little about the device.

### School 4: Less, but better (Rams, red-green-delete)
- Core claim: no part without a red it turns green. One JDK, one test runtime, one formatter.
- Sees what others miss: two analyzers, two JDKs and two screenshot engines double maintenance and halve attention.

### School 5: Provenance (SLSA, Reproducible Builds)
- Core claim: an artifact is trustworthy when an independent rebuild yields the same bytes and the artifact names its source.
- Sees what others miss: an APK signed inside a build can't be compared between builds, because the signature differs every time.

## MODE 2 — COLLISIONS

### Clash 1: School 4 (one tool) vs a fuller analyzer set (detekt)
- detekt adds complexity and smell rules that ktlint lacks. Its stable 1.23.8 embeds the Kotlin 2.0.21 compiler, though, and detekt 2 (built for Kotlin 2.4) is alpha. A detekt gate on Kotlin 2.4 would rest on an analyzer that doesn't know the language version, and that is a false green, which School 2 forbids. That settles it.

### Clash 2: School 1 (keep what's installed: JDK 17) vs School 3 (test the target API)
- Robolectric 4.17 refuses API 36 on Java 17 ("Android SDK 36 requires Java 21"). Staying on 17 means Compose UI tests on API 34 or lower for an app that targets 37. School 3 wins, and School 4 extends the ruling to the whole lane: JVM repos move to 21 too, so one JDK serves every Kotlin repo.

### Clash 3: School 1 (lock everything, the plugin classpath included) vs School 2 (what actually works)
- Strict buildscript locks resolve Kotlin Multiplatform plugin dependencies differently from the run that writes them. With Roborazzi 1.76.0, the locked plugin classpath gains `junit:junit` and `hamcrest-core`, which the written lock state lacks, so every later build fails. The unlocked classpath doesn't contain them at all. The verification metadata already rejects any plugin artifact it doesn't list, so School 1's goal (nothing unreviewed runs) survives without the buildscript lock.

### Clash 4: Convenience (`signingConfig`) vs Schools 1 and 5
- A `signingConfig` puts the key and its password into the Gradle process and makes every built APK unique. Building unsigned and signing with `apksigner` afterwards keeps the key out of the build, and the unsigned bytes can be compared. There's no real tension; the cost is one extra command at release time.

## MODE 3 — DECISIONS

1. **ktlint only**, run as a `JavaExec` task over a locked, verified configuration rather than through a third-party plugin, plus compiler warnings as errors and Android Lint. detekt is revisited when detekt 2 is stable, and only for a named gap.
2. **JDK 21** for the whole lane.
3. **Lock project configurations strictly; don't lock the buildscript classpath.** Exact plugin versions in the catalog and the verification metadata pin plugins.
4. **Sign outside Gradle** with `apksigner`, check the certificate digest against a committed `signing/release-cert.sha256`, and compare unsigned APKs for reproducibility.
5. **Roborazzi** on the same Robolectric runtime as the Compose UI tests (School 4). Paparazzi's last stable release is from 2024, and Google's standalone plugin is no longer maintained. The proof showed that Robolectric's native graphics render AGSL `RuntimeShader`s, so shader screens get screenshot tests too.
6. **The JVM lane joins per-release conformance now** (`scripts/lane-conformance.py kotlin`). The Android addendum was proven once on a sample app; per-release runs wait until every release machine and CI have an Android SDK (follow-up task).
7. **Explicit selection.** Java builds use the Kotlin DSL too, so a `settings.gradle.kts` doesn't identify the language.

## REFUTATIONS RECORDED DURING THE PROOF

Each item was a draft block that looked right and failed when run:

- **JDK 17.** Robolectric 4.17 on API 36 needs Java 21 and, on 21, `--add-exports=java.base/jdk.internal.access=ALL-UNNAMED`.
- **Buildscript locking.** See Clash 3; the first JVM fixture passed only because it had no multiplatform plugin.
- **Build-root hook.** `val buildRoot = …` at script level, captured by `gradle.lifecycle.beforeProject`, breaks the configuration cache ("cannot serialize Gradle script object references"). The variable is now read inside the action, and the harness sets `GRADLE_BUILD_ROOT` so the hook is exercised at every release.
- **`resolveAll` on Android.** Resolving every resolvable configuration fails on AGP's variant-ambiguous configurations. Android lock state comes from running the gate tasks with `--write-locks`.
- **Robolectric's own download.** By default Robolectric fetched 204 MB of `android-all-instrumented` into `~/.m2` on `/home`, outside locking and verification. It now runs offline against a jar resolved through a locked, verified Gradle configuration.
- **`createComposeRule`** from `ui.test.junit4` is deprecated in Compose 1.12; warnings-as-errors rejected it, and the lane names the `junit4.v2` rule.
- **The first Compose-rules probe** (a missing `modifier`) didn't fire, so it proved nothing. Debug output showed the ruleset loads; the probe now uses `compose:mutable-params-check`.
- **The JVM probes:** K2 reports no warning for an unused variable (the probe uses a deprecated call), and `--quiet` hides failing test names (the probe matches `There were failing tests`).

## ACCEPTED RESIDUALS AND HANDOFFS

- The workstation has only JDK 17 installed. The proof used a checksum-verified Temurin 21.0.13 in `/data` scratch. Installing JDK 21 is workstation provisioning (infra/workstation).
- Reproducibility is proven on one machine; builds on different machines are not yet proven.
- Device behaviour (GPU timing, gestures, IME, other apps) needs the consumer's device protocol and the operator's authorization.
- Kotlin 2.4.21 is tested with AGP up to 9.3.1; the lane runs AGP 9.4.1 because it is the first AGP that compiles against API 37.
