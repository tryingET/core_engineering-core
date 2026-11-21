# ---
# summary: "Offline scenarios for the kotlin lane and its kotlin-android addendum: pins agree across blocks and gates, and each lesson from the AK8300 proof stays in the config blocks."
# read_when:
#   - "Changing engineering-kotlin.md, engineering-kotlin.android.md, or their config blocks and gates."
#   - "Moving a Gradle, Kotlin, JDK, AGP, ktlint, Robolectric or Roborazzi pin."
# ---

from __future__ import annotations

import hashlib
import re
import tomllib
import unittest

from test_lane_ts_configs import load_harness

HARNESS = load_harness()
LANES_DIR = HARNESS.ROOT / "src" / "engineering_core" / "lanes"
FIXTURE = HARNESS.ROOT / "tests" / "fixtures" / "lane-conformance" / "kotlin"


def lane_text(name: str) -> str:
    return (LANES_DIR / name).read_text(encoding="utf-8")


def gradle_commands(gates: dict[str, tuple[str, ...]]) -> list[str]:
    """Gates that run Gradle tasks (`./gradlew --version` resolves nothing)."""
    return [argv[-1] for argv in gates.values() if "gradlew" in argv[-1] and "gradlew --version" not in argv[-1]]


class KotlinLaneFeature(unittest.TestCase):
    """Feature: a repo following the kotlin lane builds from pinned, verified, locked inputs."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = lane_text("engineering-kotlin.md")
        cls.blocks = HARNESS.labeled_blocks(cls.doc)
        cls.gates = dict(HARNESS.quality_gates(cls.doc))

    def command(self, gate: str) -> str:
        self.assertIn(gate, self.gates, f"missing gate {gate}")
        return self.gates[gate][-1]

    def test_scenario_lane_declares_executable_gates(self) -> None:
        for gate in ("toolchain", "wrapper", "supply-chain", "budget", "fmt", "test", "build"):
            self.command(gate)

    def test_scenario_every_gradle_gate_uses_the_wrapper_and_strict_verification(self) -> None:
        # Given gradle.properties may say lenient or off, the command line must win
        commands = gradle_commands(self.gates)
        self.assertTrue(commands)
        for command in commands:
            self.assertIn("./gradlew", command)
            self.assertIn("--dependency-verification strict", command, command)

    def test_scenario_wrapper_pins_agree_with_the_gates_and_the_fixture(self) -> None:
        props = self.blocks["gradle/wrapper/gradle-wrapper.properties"]
        version = re.search(r"gradle-(\S+?)-bin\.zip", props).group(1)
        dist_sha = re.search(r"^distributionSha256Sum=([0-9a-f]{64})$", props, re.M).group(1)
        self.assertIn(f"Gradle {version}", self.command("toolchain"))
        self.assertIn(f"distributionSha256Sum={dist_sha}", self.command("wrapper"))
        jar_sha = re.search(r"([0-9a-f]{64})  gradle/wrapper/gradle-wrapper\.jar", self.command("wrapper")).group(1)
        # Then the committed fixture jar is the one Gradle published for that release
        self.assertEqual(hashlib.sha256((FIXTURE / "wrapper" / "gradle-wrapper.jar").read_bytes()).hexdigest(), jar_sha)

    def test_scenario_jdk_pin_agrees_between_toolchain_and_gate(self) -> None:
        jdk = re.search(r"jvmToolchain\((\d+)\)", self.blocks["build.gradle.kts"]).group(1)
        self.assertIn(f'version "{jdk}\\.', self.command("toolchain"))
        self.assertIn("org.gradle.java.installations.auto-download=false", self.blocks["gradle.properties"])

    def test_scenario_project_configurations_lock_strictly_but_the_buildscript_does_not(self) -> None:
        build = self.blocks["build.gradle.kts"]
        self.assertIn("lockAllConfigurations()", build)
        self.assertIn("LockMode.STRICT", build)
        # Strict buildscript locks mis-resolve Kotlin Multiplatform plugins (AK8300 proof)
        self.assertNotIn("activateDependencyLocking", build)
        self.assertIn("RepositoriesMode.FAIL_ON_PROJECT_REPOS", self.blocks["settings.gradle.kts"])

    def test_scenario_catalog_has_no_dynamic_versions(self) -> None:
        catalog = tomllib.loads(self.blocks["gradle/libs.versions.toml"])
        for name, version in catalog["versions"].items():
            self.assertRegex(version, r"^\d+(\.\d+)+$", name)

    def test_scenario_build_root_hook_survives_the_configuration_cache(self) -> None:
        settings = self.blocks["settings.gradle.kts"]
        hook = settings.split("gradle.lifecycle.beforeProject {", 1)
        self.assertEqual(len(hook), 2)
        # A script-level value captured by the isolated action can't be serialized
        self.assertIn('providers.environmentVariable("GRADLE_BUILD_ROOT")', hook[1])
        self.assertNotIn("val buildRoot", hook[0])

    def test_scenario_caches_and_temp_files_stay_off_home_and_tmp(self) -> None:
        script = self.blocks["scripts/gradle.sh (workstation example)"]
        self.assertIn("/data/", script)
        self.assertIn("-Djava.io.tmpdir=", script)
        self.assertIn("--no-daemon", script)
        self.assertIn("heavy-job run", self.doc)

    def test_scenario_dependency_review_never_reads_an_uncovered_scan_as_clean(self) -> None:
        self.assertIn("dep-viz: not covered (Gradle)", self.doc)
        discipline = (HARNESS.ROOT / "src" / "engineering_core" / "disciplines" / "dependency-governance.md").read_text(encoding="utf-8")
        self.assertIn("## Scanner coverage", discipline)
        self.assertIn("Never record it as `clean`", discipline)

    def test_scenario_build_scripts_avoid_deprecated_kotlin_dsl_delegates_and_fail_on_dsl_warnings(self) -> None:
        # Given Gradle 9.6 deprecated `by configurations.creating` and `by tasks.registering`
        build = self.blocks["build.gradle.kts"]
        props = self.blocks["gradle.properties"]
        # Then the lane build script uses the direct APIs and turns Kotlin DSL warnings into errors
        self.assertNotIn("by configurations.creating", build)
        self.assertNotIn("by tasks.registering", build)
        self.assertIn('configurations.create("ktlint")', build)
        self.assertIn('tasks.register<JavaExec>("ktlintCheck")', build)
        self.assertIn("org.gradle.kotlin.dsl.allWarningsAsErrors=true", props)


class KotlinAndroidAddendumFeature(unittest.TestCase):
    """Feature: an Android repo on the kotlin lane keeps the lane's pins and the proof's lessons."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.doc = lane_text("engineering-kotlin.android.md")
        cls.blocks = HARNESS.labeled_blocks(cls.doc)
        cls.gates = dict(HARNESS.quality_gates(cls.doc.replace("**Android quality gates:**", "**Quality gates:**")))
        cls.lane_blocks = HARNESS.labeled_blocks(lane_text("engineering-kotlin.md"))

    def test_scenario_versions_agree_with_the_lane(self) -> None:
        android = tomllib.loads(self.blocks["gradle/libs.versions.toml"])["versions"]
        lane = tomllib.loads(self.lane_blocks["gradle/libs.versions.toml"])["versions"]
        for name in ("kotlin", "ktlint"):
            self.assertEqual(android[name], lane[name], name)
        jdk = re.search(r"jvmToolchain\((\d+)\)", self.lane_blocks["build.gradle.kts"]).group(1)
        self.assertIn(f"jvmToolchain({jdk})", self.blocks["app/build.gradle.kts"])

    def test_scenario_android_gates_cover_tests_screenshots_lint_release_and_permissions(self) -> None:
        for gate in ("fmt", "test", "screenshots", "lint", "build", "permissions"):
            self.assertIn(gate, self.gates)
        for command in gradle_commands(self.gates):
            self.assertIn("--dependency-verification strict", command, command)
        self.assertIn("diff -u app/permissions.txt -", self.gates["permissions"][-1])

    def test_scenario_robolectric_runs_offline_from_a_locked_and_verified_jar(self) -> None:
        app = self.blocks["app/build.gradle.kts"]
        self.assertIn('systemProperty("robolectric.offline", "true")', app)
        self.assertIn("robolectricRuntime(libs.robolectric.android.all)", app)
        self.assertIn("--add-exports=java.base/jdk.internal.access=ALL-UNNAMED", app)
        catalog = tomllib.loads(self.blocks["gradle/libs.versions.toml"])
        self.assertEqual(catalog["libraries"]["robolectric-android-all"]["module"], "org.robolectric:android-all-instrumented")

    def test_scenario_release_apk_is_unsigned_and_carries_no_play_only_blob(self) -> None:
        app = self.blocks["app/build.gradle.kts"]
        self.assertNotIn("signingConfig", app)
        self.assertIn("includeInApk = false", app)
        self.assertIn("isMinifyEnabled = true", app)
        # vcsInfo stays on: the APK records its commit
        self.assertNotIn("vcsInfo", app)

    def test_scenario_lint_only_ignores_version_currency(self) -> None:
        app = self.blocks["app/build.gradle.kts"]
        disabled = re.search(r"disable \+= setOf\(([^)]*)\)", app).group(1)
        self.assertEqual(
            sorted(re.findall(r'"(\w+)"', disabled)),
            ["AndroidGradlePluginVersion", "GradleDependency", "NewerVersionAvailable"],
        )
        self.assertIn("warningsAsErrors = true", app)

    def test_scenario_no_blanket_resolution_and_no_buildscript_locks(self) -> None:
        self.assertNotIn('register("resolveAll")', self.blocks["settings.gradle.kts"] + self.blocks["build.gradle.kts"])
        self.assertNotIn("activateDependencyLocking", self.blocks["build.gradle.kts"])
        self.assertIn("junit4.v2", self.doc)

    def test_scenario_android_build_scripts_avoid_deprecated_kotlin_dsl_delegates_and_fail_on_dsl_warnings(self) -> None:
        # Given Gradle 9.6 deprecated `by configurations.creating` and `by tasks.registering`
        root_build = self.blocks["build.gradle.kts"]
        app_build = self.blocks["app/build.gradle.kts"]
        props = self.blocks["gradle.properties"]
        # Then both Android build scripts use the direct APIs and fail on Kotlin DSL warnings
        for script in (root_build, app_build):
            self.assertNotIn("by configurations.creating", script)
            self.assertNotIn("by tasks.registering", script)
        self.assertIn('configurations.create("ktlint")', root_build)
        self.assertIn('configurations.create("robolectricRuntime")', app_build)
        self.assertIn('tasks.register<Sync>("syncRobolectricJars")', app_build)
        self.assertIn("org.gradle.kotlin.dsl.allWarningsAsErrors=true", props)


if __name__ == "__main__":
    unittest.main()
