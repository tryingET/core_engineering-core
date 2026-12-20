"""The packaged skill copy, and the wrapper that syncs it with the projection (AK9432)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / "scripts" / "sync-skill-assets.py"
GENERATOR = ROOT / "scripts" / "build_skill_projection.py"
ASSET = "skills/engineering-core/SKILL.md"
FLEET_ROOT_ENV = "ENGINEERING_CORE_FLEET_ROOT"


class SkillAssetTests(unittest.TestCase):
    def test_skill_projection_matches_packaged_source(self) -> None:
        source = ROOT / "src" / "engineering_core" / "skill" / "SKILL.md"
        projection = ROOT / "skills" / "engineering-core" / "SKILL.md"
        self.assertEqual(source.read_bytes(), projection.read_bytes())


class SyncTests(unittest.TestCase):
    """Only copies of both scripts in a disposable repository may run in write mode."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.pop(FLEET_ROOT_ENV, None)
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        (self.root / "scripts").mkdir()
        self.wrapper = self.root / "scripts" / WRAPPER.name
        shutil.copyfile(WRAPPER, self.wrapper)
        shutil.copyfile(GENERATOR, self.root / "scripts" / GENERATOR.name)
        self.skills = self.root / "skills"
        for name in ("lanes", "disciplines"):
            source = self.root / "src" / "engineering_core" / name
            source.mkdir(parents=True)
            (self.root / name).symlink_to(source, target_is_directory=True)
        for lane in ("clean", "edited", "experiment", "stay"):
            self.doc(lane).write_text(f"# {lane}\n")
        (self.root / "disciplines/validation.md").write_text("# Validation\n")
        self.source = self.root / "src" / "engineering_core" / "skill" / "SKILL.md"
        self.source.parent.mkdir()
        self.source.write_bytes(b"packaged v1\n")
        self.asset = self.root / ASSET
        # The fixture is built without the wrapper, so its write mode is what the tests prove.
        self.git("init", "-q")
        self.run_script(GENERATOR.name)
        self.asset.parent.mkdir()
        self.asset.write_bytes(b"packaged v1\n")
        self.commit()

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org", *args],
            env=self.env, cwd=self.root, text=True, capture_output=True, check=True, timeout=10,
        ).stdout.strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")

    def doc(self, lane):
        return self.root / "lanes" / f"engineering-{lane}.md"

    def skill(self, lane):
        return self.skills / f"ec-lane-{lane}" / "SKILL.md"

    def run_script(self, name, *args, expected=0):
        result = subprocess.run(
            [sys.executable, str(self.root / "scripts" / name), *args], cwd=self.root, env=self.env,
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def sync(self, *args, expected=0):
        return self.run_script(WRAPPER.name, *args, expected=expected)

    def snapshot(self):
        """Ignored and hidden entries, link destinations, the Git index and same-byte rewrites."""
        inventory = {}
        for path in self.root.rglob("*"):
            name = path.relative_to(self.root)
            if name.parts[0] == ".git" and str(name) != ".git/index":
                continue
            info = path.lstat()
            payload = None
            if stat.S_ISLNK(info.st_mode):
                payload = path.readlink()
            elif stat.S_ISREG(info.st_mode):
                payload = path.read_bytes()
            inventory[name] = (info.st_mode, info.st_ino, info.st_mtime_ns, payload)
        return inventory

    def assert_unchanged(self, before):
        after = self.snapshot()
        self.assertEqual(sorted(before), sorted(after))
        for name in before:
            self.assertEqual(before[name], after[name], name)

    def assert_blocked(self, *messages):
        """Neither the check nor the write may change anything, and both name the conflict."""
        before = self.snapshot()
        errors = ""
        for args, status, verdict in ((("--check",), 1, "a sync would write nothing"),
                                      ((), 2, "nothing was written")):
            with self.subTest(command=args or "sync"):
                errors = self.sync(*args, expected=status)
                self.assert_unchanged(before)
                for message in ("blocked", verdict, *messages):
                    self.assertIn(str(message), errors)
                self.assertEqual(errors.count("Preserve local work"), 1, errors)
                self.assertNotIn("run scripts/sync-skill-assets.py", errors)
        return errors

    def pending(self):
        """A wanted copy, a wanted rewrite and a wanted retirement, all safe on their own."""
        self.source.write_bytes(b"packaged v2\n")
        self.doc("stay").write_text("# stay\n\nnew body\n")
        self.doc("clean").unlink()

    def assert_converged(self):
        self.assertEqual(self.asset.read_bytes(), b"packaged v2\n")
        self.assertEqual(stat.S_IMODE(self.asset.lstat().st_mode) & 0o111, 0)
        self.assertIn("new body", self.skill("stay").read_text())
        self.assertFalse(self.skill("clean").parent.exists())
        after = self.snapshot()
        self.sync()
        self.assert_unchanged(after)
        self.sync("--check")
        self.assert_unchanged(after)

    def test_check_reports_both_kinds_of_drift_and_writes_nothing(self):
        self.pending()
        before = self.snapshot()
        errors = self.sync("--check", expected=1)
        self.assert_unchanged(before)
        for message in (f"stale asset: {ASSET}", "stale projection: skills/ec-lane-stay/SKILL.md",
                        "orphaned projection: skills/ec-lane-clean", "run scripts/sync-skill-assets.py"):
            self.assertIn(message, errors)
        self.assertNotIn("blocked", errors)

    def test_check_fails_on_drift_of_the_copy_alone(self):
        for name, drift in (("stale", lambda: self.source.write_bytes(b"packaged v2\n")),
                            ("missing", self.asset.unlink)):
            with self.subTest(case=name):
                drift()
                before = self.snapshot()
                errors = self.sync("--check", expected=1)
                self.assert_unchanged(before)
                self.assertIn(f"stale asset: {ASSET}", errors)
                self.assertIn("run scripts/sync-skill-assets.py", errors)
                self.assertNotIn("blocked", errors)

    def test_conflicts_in_both_outputs_are_reported_together_before_any_write(self):
        self.pending()
        self.asset.write_bytes(b"local notes\n")
        self.skill("stay").write_text("local skill notes\n")
        self.assert_blocked(f"blocked: {ASSET}: bytes differ from HEAD",
                            "skills/ec-lane-stay/SKILL.md: bytes differ from HEAD")

    def test_closed_or_full_output_cannot_leave_a_half_applied_sync(self):
        if not Path("/dev/full").exists():
            self.skipTest("needs /dev/full")

        def run(*args, closed=False, **env):
            with open("/dev/full", "w") as full:
                return subprocess.run(
                    [sys.executable, str(self.wrapper), *args], cwd=self.root, env={**self.env, **env},
                    stdout=None if closed else full, close_fds=True, stderr=subprocess.PIPE, text=True,
                    timeout=30, preexec_fn=(lambda: os.close(1)) if closed else None,
                )

        for closed in (False, True):
            for env in ({}, {"PYTHONUNBUFFERED": "1"}):
                with self.subTest(closed=closed, env=env):
                    self.setUp()
                    result = run("--check", closed=closed, **env)
                    self.assertEqual((result.returncode, result.stderr), (0, ""))
                    self.pending()
                    result = run(closed=closed, **env)
                    self.assertEqual((result.returncode, result.stderr), (0, ""))
                    self.assert_converged()

    def test_sync_repairs_stale_asset_and_projection_then_is_a_no_op(self):
        self.pending()
        self.doc("added").write_text("# added\n")
        untouched = self.snapshot()[Path("skills/ec-lane-edited/SKILL.md")]
        self.sync()
        self.assert_converged()
        self.assertIn("# added", self.skill("added").read_text())
        self.assertEqual(untouched, self.snapshot()[Path("skills/ec-lane-edited/SKILL.md")])
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")

    def test_generated_output_is_replaceable_again_only_once_committed(self):
        self.pending()
        self.sync()
        self.source.write_bytes(b"packaged v3\n")
        self.assert_blocked(ASSET, "bytes differ from HEAD")
        self.commit()
        self.sync()
        self.assertEqual(self.asset.read_bytes(), b"packaged v3\n")

    def test_missing_asset_and_missing_output_are_recreated(self):
        wanted = self.skill("stay").read_bytes()
        self.asset.unlink()
        self.asset.parent.rmdir()
        self.skill("stay").unlink()
        before = self.snapshot()
        errors = self.sync("--check", expected=1)
        self.assert_unchanged(before)
        self.assertIn(f"stale asset: {ASSET}", errors)
        self.assertIn("stale projection: skills/ec-lane-stay/SKILL.md", errors)
        self.sync()
        self.assertEqual(self.asset.read_bytes(), b"packaged v1\n")
        self.assertEqual(self.skill("stay").read_bytes(), wanted)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_new_repository_without_commits_or_output_is_bootstrapped(self):
        shutil.rmtree(self.root / ".git")
        shutil.rmtree(self.skills)
        self.git("init", "-q")
        self.sync("--check", expected=1)
        self.assertFalse(self.skills.exists())
        self.sync()
        self.assertEqual(self.asset.read_bytes(), b"packaged v1\n")
        self.sync("--check")

    def test_projection_conflicts_hold_back_the_pending_copy_until_resolved(self):
        self.pending()
        self.doc("edited").unlink()
        self.doc("experiment").unlink()
        edited = self.skill("edited")
        original = edited.read_bytes()
        edited.write_bytes(original + b"human edit")
        draft = self.skill("experiment").parent / "references/important-draft.md"
        draft.parent.mkdir()
        draft.write_text("still needed")
        (self.root / ".gitignore").write_text("references/\n")
        errors = self.assert_blocked("skills/ec-lane-edited/SKILL.md", "modified",
                                     "skills/ec-lane-experiment/references/important-draft.md")
        self.assertNotIn(f"blocked: {ASSET}", errors)
        self.assertEqual(self.asset.read_bytes(), b"packaged v1\n")
        self.assertIn(f"stale asset: {ASSET}", self.sync("--check", expected=1))

        # The maintainer preserves both drafts elsewhere, deliberately.
        edited.rename(self.root / "saved.md")
        edited.write_bytes(original)
        draft.parent.rename(self.root / "saved-references")
        self.sync()
        self.assert_converged()
        for lane in ("edited", "experiment"):
            self.assertFalse(self.skill(lane).parent.exists())
        self.assertEqual((self.root / "saved.md").read_bytes(), original + b"human edit")
        self.assertEqual((self.root / "saved-references" / draft.name).read_text(), "still needed")

    def test_edited_copy_holds_back_safe_projection_changes_until_resolved(self):
        self.pending()
        self.asset.write_bytes(b"packaged v1\nlocal notes\n")
        errors = self.assert_blocked(f"blocked: {ASSET}: bytes differ from HEAD")
        self.assertNotIn("blocked: skills/ec-", errors)
        self.assertIn("stale projection: skills/ec-lane-stay/SKILL.md", self.sync("--check", expected=1))
        self.assertTrue(self.skill("clean").exists())

        self.asset.rename(self.root / "saved.md")
        self.git("checkout", "HEAD", "--", ASSET)
        self.sync()
        self.assert_converged()
        self.assertEqual((self.root / "saved.md").read_bytes(), b"packaged v1\nlocal notes\n")

    def test_unproven_destinations_are_never_replaced_or_followed(self):
        def replace(make):
            self.asset.unlink()
            make()

        def untracked():
            self.git("rm", "-q", "--cached", ASSET)
            self.git("commit", "-qm", "someone stopped tracking the copy")

        def staged():
            self.asset.write_bytes(b"staged draft\n")
            self.git("add", ASSET)
            self.asset.write_bytes(b"packaged v1\n")

        cases = {
            "symlink": (lambda: replace(lambda: self.asset.symlink_to(self.root / "private.md")),
                        "not a single regular file"),
            "hardlink": (lambda: replace(lambda: os.link(self.root / "private.md", self.asset)),
                         "not a single regular file"),
            "directory": (lambda: replace(self.asset.mkdir), "not a single regular file"),
            "linked parent": (lambda: (self.asset.parent.rename(self.root / "elsewhere"),
                                       self.asset.parent.symlink_to(self.root / "elsewhere")),
                              "skills/engineering-core: expected a directory"),
            "untracked": (untracked, "not a regular Git-tracked file at HEAD"),
            "staged": (staged, "Git index differs from HEAD"),
            "staged deletion": (lambda: self.git("rm", "-q", ASSET), "Git index differs from HEAD"),
            "executable": (lambda: self.asset.chmod(0o755), "unexpected executable mode"),
        }
        for name, (damage, message) in cases.items():
            with self.subTest(case=name):
                self.setUp()
                (self.root / "private.md").write_text("not ours")
                self.commit()
                self.pending()
                damage()
                self.assert_blocked(ASSET.rpartition("/")[0], message)
                self.assertEqual((self.root / "private.md").read_text(), "not ours")
                self.assertTrue(self.skill("clean").exists())

    def test_read_only_destination_cannot_leave_a_half_applied_sync(self):
        self.pending()
        for path, mode in ((self.asset, 0o444), (self.asset.parent, 0o555), (self.skills, 0o555)):
            with self.subTest(path=path):
                original = stat.S_IMODE(path.stat().st_mode)
                if path == self.skills:
                    self.asset.unlink()
                    self.asset.parent.rmdir()
                try:
                    path.chmod(mode)
                    if os.access(path, os.W_OK):
                        self.skipTest("process bypasses filesystem permissions")
                    self.assert_blocked(f"blocked: {ASSET}", "not writable")
                finally:
                    path.chmod(original)

    def test_missing_packaged_source_is_a_conflict_not_a_removal(self):
        self.pending()
        self.source.unlink()
        self.assert_blocked("src/engineering_core/skill/SKILL.md")
        self.assertEqual(self.asset.read_bytes(), b"packaged v1\n")

    def test_unreadable_lane_sources_block_the_copy_too(self):
        self.pending()
        (self.root / "lanes").unlink()
        self.assert_blocked("lanes")
        self.assertEqual(self.asset.read_bytes(), b"packaged v1\n")

    def test_generator_diagnostics_and_fleet_validation_survive_the_wrapper(self):
        self.env[FLEET_ROOT_ENV] = str(ROOT / "tests" / "fixtures" / "skill-profile-fleet-missing")
        before = self.snapshot()
        errors = self.sync("--check", expected=1)
        self.assert_unchanged(before)
        self.assertIn("unknown profile", errors)
        self.assertIn("a sync cannot repair this", errors)
        self.assertNotIn("blocked", errors)
        self.assertNotIn("run scripts/sync-skill-assets.py", errors)
        self.pending()
        self.sync()  # fleet references are a check concern; they never stop a safe write
        self.assertEqual(self.asset.read_bytes(), b"packaged v2\n")

    def load(self):
        """Execute only the copies, with their own ROOT, even for in-process timing tests."""
        saved = (sys.dont_write_bytecode, list(sys.path), sys.modules.pop("build_skill_projection", None))

        def restore():
            sys.dont_write_bytecode, sys.path[:] = saved[0], saved[1]
            sys.modules.pop("build_skill_projection", None)
            if saved[2] is not None:
                sys.modules["build_skill_projection"] = saved[2]

        self.addCleanup(restore)
        patch = mock.patch.dict(os.environ, self.env, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        spec = importlib.util.spec_from_file_location("fixture_sync", self.wrapper)
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        self.assertEqual(fixture.ROOT, self.root)
        return fixture

    def sync_with(self, fixture, target, replacement):
        errors = io.StringIO()
        with mock.patch.object(*target, replacement):
            with contextlib.redirect_stderr(errors), contextlib.redirect_stdout(io.StringIO()):
                status = fixture.sync()
        return status, errors.getvalue()

    def test_late_change_of_the_copy_survives_and_is_reported(self):
        def edit():
            self.asset.write_bytes(b"late edit\n")

        def stage():
            self.asset.write_bytes(b"late staged draft\n")
            self.git("add", ASSET)
            self.asset.write_bytes(b"packaged v1\n")

        def create():
            self.asset.write_bytes(b"late arrival\n")

        for name, late, missing, survivor, message in (
            ("edit", edit, False, b"late edit\n", "changed during sync"),
            ("stage", stage, False, b"packaged v1\n", "Git index differs from HEAD"),
            ("create", create, True, b"late arrival\n", "changed during sync"),
        ):
            with self.subTest(case=name):
                self.setUp()
                fixture = self.load()
                self.pending()
                if missing:
                    self.asset.unlink()
                generate = fixture.projection.generate

                def then_late():
                    summary = generate()
                    late()
                    return summary

                status, errors = self.sync_with(fixture, (fixture.projection, "generate"), then_late)
                self.assertEqual(status, 2)
                self.assertEqual(self.asset.read_bytes(), survivor)
                self.assertIn(f"blocked: {ASSET}: {message}", errors)
                self.assertIn(f"the projection was regenerated; {ASSET} was not written", errors)

    def test_file_arriving_inside_the_final_window_is_not_overwritten(self):
        fixture = self.load()
        self.pending()
        self.asset.unlink()
        self.asset.parent.rmdir()
        mkdir = Path.mkdir

        def arrive_first(path, *args, **kwargs):
            mkdir(path, *args, **kwargs)
            if path == self.asset.parent:
                self.asset.write_bytes(b"late arrival\n")

        status, errors = self.sync_with(fixture, (Path, "mkdir"), arrive_first)
        self.assertEqual(status, 2)
        self.assertEqual(self.asset.read_bytes(), b"late arrival\n")
        self.assertIn(f"the projection was regenerated; {ASSET} was not written", errors)

    def only_the_copy(self):
        return [path.name for path in self.asset.parent.iterdir()] == ["SKILL.md"]

    def test_failed_write_keeps_the_committed_copy_whole_and_a_rerun_converges(self):
        fixture = self.load()
        self.pending()
        self.asset.chmod(0o640)

        def full(source, target):
            raise OSError(28, "No space left on device")

        status, errors = self.sync_with(fixture, (fixture.os, "replace"), full)
        self.assertEqual(status, 2)
        self.assertEqual(self.asset.read_bytes(), b"packaged v1\n")
        self.assertTrue(self.only_the_copy())
        self.assertIn(f"the projection was regenerated; {ASSET} was not written", errors)
        self.sync()
        self.assertEqual(stat.S_IMODE(self.asset.lstat().st_mode), 0o640)
        self.assert_converged()

    def test_failed_creation_leaves_no_partial_copy_and_a_rerun_converges(self):
        fixture = self.load()
        self.pending()
        self.asset.unlink()
        opened = Path.open

        def full(path, mode="r", *args, **kwargs):
            stream = opened(path, mode, *args, **kwargs)
            if path == self.asset and mode == "xb":
                stream.write(b"pack")
                stream.close()
                raise OSError(28, "No space left on device")
            return stream

        status, errors = self.sync_with(fixture, (Path, "open"), full)
        self.assertEqual(status, 2)
        self.assertEqual(list(self.asset.parent.iterdir()), [])
        self.sync()
        self.assert_converged()

    def test_bytes_left_by_an_interrupted_sync_are_reported_and_kept(self):
        self.pending()
        leftover = self.asset.with_name(".SKILL.md.k1ll3d.sync")
        leftover.write_bytes(b"packaged v")
        self.assert_blocked(leftover.relative_to(self.root), "left by an interrupted sync")
        self.source.write_bytes(b"packaged v1\n")  # even when the copy itself is current
        self.assertIn("left by an interrupted sync", self.sync("--check", expected=1))
        leftover.unlink()
        self.source.write_bytes(b"packaged v2\n")
        self.sync()
        self.assert_converged()

    def test_stopped_generation_says_what_may_have_been_written(self):
        fixture = self.load()
        self.pending()

        def stop():
            raise ValueError("skills/ec-lane-stay/SKILL.md: changed during generation")

        status, errors = self.sync_with(fixture, (fixture.projection, "generate"), stop)
        self.assertEqual(status, 2)
        self.assertEqual(self.asset.read_bytes(), b"packaged v1\n")
        self.assertIn(f"the projection may be partly regenerated; {ASSET} was not written", errors)
        self.assertNotIn("nothing was written", errors)


if __name__ == "__main__":
    unittest.main()
