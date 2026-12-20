"""Tests for the pi skill projection (task 5099)."""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "build_skill_projection.py"
SKILLS_DIR = ROOT / "skills"
# Agent Skills spec (enforced by Pi's validateName): lowercase a-z, 0-9, single hyphens.
SPEC_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

spec = importlib.util.spec_from_file_location("build_skill_projection", SCRIPT)
bsp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bsp)


class GenerationTests(unittest.TestCase):
    """Only a script copied into a disposable repository may run in write mode."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.pop(bsp.FLEET_ROOT_ENV, None)
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.script = self.root / "scripts" / SCRIPT.name
        self.script.parent.mkdir()
        shutil.copyfile(SCRIPT, self.script)
        self.skills = self.root / "skills"
        self.skills.mkdir()
        for name in ("lanes", "disciplines"):
            source = self.root / "src" / "engineering_core" / name
            source.mkdir(parents=True)
            (self.root / name).symlink_to(source, target_is_directory=True)
        for lane in ("clean", "edited", "experiment", "stay"):
            self.doc(lane).write_text(f"# {lane}\n")
        (self.root / "disciplines/validation.md").write_text("# Validation\n")
        self.git("init", "-q")
        self.run_cli()
        self.commit()

    def git(self, *args, data=None):
        return subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=test@example.org", *args],
            env=self.env, cwd=self.root, input=data, text=True, capture_output=True, check=True, timeout=10,
        ).stdout.strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")

    def doc(self, lane):
        return self.root / "lanes" / f"engineering-{lane}.md"

    def skill(self, lane):
        return self.skills / f"ec-lane-{lane}" / "SKILL.md"

    def run_cli(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, str(self.script), *args], cwd=self.root, env=self.env,
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, expected, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def snapshot(self):
        """Include ignored and hidden entries, link destinations and even same-byte rewrites."""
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

    def assert_blocked(self, *messages):
        before = self.snapshot()
        for args in (("--check",), ()):
            with self.subTest(command=args or "generate"):
                errors = self.run_cli(*args, expected=2)
                self.assertEqual(before, self.snapshot())
                for message in ("blocked", *messages):
                    self.assertIn(str(message), errors)

    def test_mixed_orphans_preserve_draft_then_converge_after_resolution(self):
        self.doc("clean").rename(self.doc("replacement"))
        self.doc("edited").unlink()
        self.doc("experiment").unlink()
        edited = self.skill("edited")
        original = edited.read_bytes()
        edited.write_bytes(original + b"human edit")
        draft = self.skill("experiment").parent / "references/important-draft.md"
        draft.parent.mkdir()
        draft.write_text("still needed")
        (self.root / ".gitignore").write_text("references/\n")
        unrelated = self.skills / "unrelated"
        unrelated.mkdir()
        (unrelated / "work").write_text("preserve")
        self.assert_blocked("skills/ec-lane-edited/SKILL.md", "modified",
                            "skills/ec-lane-experiment/references/important-draft.md")
        self.assertFalse(self.skill("replacement").exists())

        # Simulate the maintainer deliberately preserving both drafts elsewhere.
        edited.rename(self.root / "saved.md")
        edited.write_bytes(original)
        draft.parent.rename(self.root / "saved-references")
        before = self.snapshot()
        errors = self.run_cli("--check", expected=2)
        self.assertIn("orphaned projection: skills/ec-lane-clean", errors)
        self.assertNotIn("blocked", errors)
        self.assertEqual(before, self.snapshot())
        self.run_cli()
        for lane in ("clean", "edited", "experiment"):
            self.assertFalse(self.skill(lane).parent.exists())
        self.assertIn("# clean", self.skill("replacement").read_text())
        self.assertEqual((unrelated / "work").read_text(), "preserve")
        self.assertEqual((self.root / "saved-references" / draft.name).read_text(), "still needed")
        after = self.snapshot()
        self.assertEqual(before[Path("skills/ec-lane-stay/SKILL.md")],
                         after[Path("skills/ec-lane-stay/SKILL.md")])
        self.run_cli()
        self.run_cli("--check")
        self.assertEqual(after, self.snapshot())

    def test_untracked_and_tracked_impostors_are_not_owned(self):
        fake = self.skill("fake")
        fake.parent.mkdir()
        fake.write_bytes(self.skill("clean").read_bytes().replace(b"-clean", b"-fake"))
        self.assert_blocked("ec-lane-fake/SKILL.md")
        self.commit()
        self.assert_blocked("ec-lane-fake/SKILL.md", "ec-full")

    def test_ignored_dotfile_and_empty_directory_block_cleanup(self):
        self.doc("clean").unlink()
        (self.root / ".gitignore").write_text(".notes\n")
        (self.skill("clean").parent / ".notes").write_text("draft")
        (self.skills / "ec-discipline-empty").mkdir()
        self.assert_blocked("ec-lane-clean/.notes", "ec-discipline-empty")

    def test_staged_change_or_deletion_with_original_disk_bytes(self):
        self.doc("clean").unlink()
        path = self.skill("clean")
        original = path.read_bytes()
        path.write_text("new version staged")
        self.git("add", str(path))
        path.write_bytes(original)
        self.assert_blocked("ec-lane-clean/SKILL.md", "index")
        self.git("rm", "-qf", "--cached", str(path))
        self.assert_blocked("ec-lane-clean/SKILL.md", "index")

    def test_foreign_git_environment_cannot_supply_ownership(self):
        self.doc("clean").unlink()
        # A Git hook can pass its own index, masking a staged deletion in this worktree.
        alternate = self.root / "other.index"
        shutil.copyfile(self.root / ".git/index", alternate)
        self.git("rm", "-qf", "--cached", str(self.skill("clean")))
        self.env["GIT_INDEX_FILE"] = str(alternate)
        self.assert_blocked("ec-lane-clean/SKILL.md", "index")

    def test_missing_target_with_staged_change_or_deletion_is_a_conflict(self):
        self.doc("clean").unlink()
        wanted = self.skill("edited")
        wanted.write_text("different staged bytes")
        self.git("add", str(wanted))
        wanted.unlink()
        self.assert_blocked("ec-lane-edited/SKILL.md", "index")
        self.git("rm", "-f", "--cached", str(wanted))
        self.assert_blocked("ec-lane-edited/SKILL.md", "index")

    def test_committed_link_cannot_prove_profile_membership(self):
        path = "skills/profiles.json"
        oid = self.git("rev-parse", f"HEAD:{path}")
        self.git("update-index", "--cacheinfo", f"120000,{oid},{path}")
        self.git("commit", "-qm", "link, not a regular profile in HEAD")
        self.doc("stay").write_text("new body")
        self.assert_blocked(path, "not a regular Git-tracked projection")

    def test_read_only_operations_cannot_partially_apply(self):
        self.doc("clean").unlink()
        self.doc("stay").write_text("new body")
        self.doc("extra").write_text("new source")
        for path, mode in ((self.skill("stay"), 0o444), (self.skills, 0o555),
                           (self.skill("clean").parent, 0o555)):
            with self.subTest(path=path):
                original = path.stat().st_mode
                try:
                    path.chmod(mode)
                    if os.access(path, os.W_OK):
                        self.skipTest("process bypasses filesystem permissions")
                    self.assert_blocked(path.relative_to(self.root), "not writable")
                finally:
                    path.chmod(original)

    def test_extras_and_edited_skill_are_reported_together(self):
        self.doc("clean").unlink()
        skill = self.skill("clean")
        skill.write_text("edited")
        hidden = skill.parent / ".notes/empty"
        hidden.mkdir(parents=True)
        self.assert_blocked(hidden.relative_to(self.root), "ec-lane-clean/SKILL.md", "modified")

    def test_executable_and_committed_executable_are_not_projections(self):
        self.doc("clean").unlink()
        skill = self.skill("clean")
        skill.chmod(0o755)
        self.assert_blocked("ec-lane-clean/SKILL.md", "executable")
        self.git("add", "--chmod=+x", str(skill))
        self.git("commit", "-qm", "executable in HEAD")
        skill.chmod(0o644)
        self.assert_blocked("ec-lane-clean/SKILL.md", "not a regular Git-tracked projection")

    def test_retire_pristine_discipline(self):
        source = self.root / "disciplines/extra.md"
        source.write_text("# Extra\n")
        self.run_cli()
        self.commit()
        source.unlink()
        self.run_cli()
        self.assertFalse((self.skills / "ec-discipline-extra").exists())
        self.run_cli("--check")


    def test_conflict_stages_do_not_establish_ownership(self):
        self.doc("clean").unlink()
        path = self.skill("clean").relative_to(self.root).as_posix()
        oid = self.git("rev-parse", f"HEAD:{path}")
        self.git("update-index", "--index-info", data=(
            f"0 {'0' * len(oid)}\t{path}\n100644 {oid} 2\t{path}\n100644 {oid} 3\t{path}\n"
        ))
        self.assert_blocked(path, "index")

    def test_regular_file_on_disk_cannot_stand_in_for_committed_symlink(self):
        path = self.skill("clean").relative_to(self.root).as_posix()
        oid = self.git("rev-parse", f"HEAD:{path}")
        self.git("update-index", "--cacheinfo", f"120000,{oid},{path}")
        self.git("commit", "-qm", "link in HEAD, same bytes on disk")
        self.doc("clean").unlink()
        self.assert_blocked(path, "not a regular Git-tracked projection")

    def test_invalid_committed_profile_blocks_retirement(self):
        profiles = self.skills / "profiles.json"
        profiles.write_text('{"profiles": {"ec-full": ["ec-lane-clean"]}}')
        self.commit()
        self.doc("clean").unlink()
        self.assert_blocked("ec-lane-clean/SKILL.md", "skills/profiles.json", "invalid")

    def test_committed_non_skill_in_profile_is_not_disposable(self):
        self.skill("clean").write_text("manually maintained")
        self.commit()
        self.doc("clean").unlink()
        self.assert_blocked("ec-lane-clean/SKILL.md", "header")

    def test_dotted_and_hyphenated_names_cannot_silently_collide(self):
        self.doc("clean").rename(self.doc("stay.more"))
        self.doc("stay-more").write_text("# Different source\n")
        self.assert_blocked("duplicate projection ec-lane-stay-more")

    def test_invalid_new_profiles_cannot_replace_valid_ones(self):
        (self.root / "disciplines/validation.md").rename(self.root / "disciplines/other.md")
        self.assert_blocked("ec-defaults")

    def test_recheck_catches_late_edit_before_removal(self):
        # Execute only the copy, with its own ROOT, even for this in-process timing test.
        fixture_spec = importlib.util.spec_from_file_location("fixture_projection", self.script)
        fixture = importlib.util.module_from_spec(fixture_spec)
        fixture_spec.loader.exec_module(fixture)
        self.assertEqual(fixture.ROOT, self.root)
        self.doc("clean").unlink()
        skill = self.skill("clean")
        prove = fixture.require_pristine
        proofs = 0

        def late_edit(path, content):
            nonlocal proofs
            prove(path, content)
            if path == skill:
                proofs += 1
                if proofs == 2:
                    skill.write_text("late edit")

        with mock.patch.dict(os.environ, self.env, clear=True):
            with mock.patch.object(fixture, "require_pristine", late_edit):
                with self.assertRaisesRegex(ValueError, "changed during generation"):
                    fixture.generate()
        self.assertEqual(skill.read_text(), "late edit")

    def test_missing_git_executable_reports_cause(self):
        self.doc("clean").unlink()
        self.env["PATH"] = str(self.root / "no-programs")
        self.assert_blocked("ec-lane-clean/SKILL.md", "Git ownership", "'git'")

    def test_git_unavailable_or_unborn(self):
        self.doc("clean").unlink()
        (self.root / ".git").rename(self.root / "metadata")
        self.env["GIT_CEILING_DIRECTORIES"] = str(self.root.parent)
        self.assert_blocked("ec-lane-clean/SKILL.md", "Git")
        self.git("init", "-q")
        self.assert_blocked("ec-lane-clean/SKILL.md", "Git")

    def test_modified_wanted_output_and_profile_block_other_changes(self):
        self.doc("clean").unlink()
        wanted = self.skill("stay")
        wanted.write_text("keep these notes")
        profiles = self.skills / "profiles.json"
        profiles.write_text("uncommitted changes")
        self.assert_blocked("ec-lane-stay/SKILL.md", "skills/profiles.json", "modified")

    def test_update_pristine_output_and_create_missing_file(self):
        self.doc("stay").write_text("# improved")
        self.skill("edited").unlink()
        self.run_cli()
        self.assertIn("# improved", self.skill("stay").read_text())
        self.assertTrue(self.skill("edited").is_file())
        self.run_cli("--check")

    def test_missing_output_root_is_created(self):
        self.skills.rename(self.root / "backup")
        self.run_cli()
        self.run_cli("--check")
        self.assertEqual(self.skill("stay").read_bytes(),
                         (self.root / "backup/ec-lane-stay/SKILL.md").read_bytes())

    def test_missing_or_empty_source_tree_is_not_a_mass_removal(self):
        source = self.root / "disciplines"
        source.unlink()
        self.assert_blocked("disciplines")
        source.mkdir()
        (source / "README.md").write_text("notes")
        self.assert_blocked("disciplines")

    def test_unexpected_object_types_and_links_are_never_followed(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "SKILL.md").write_text("never touch")
        for lane in ("clean", "experiment"):
            self.doc(lane).unlink()
        self.skill("clean").parent.rename(self.root / "saved")
        self.skill("clean").parent.symlink_to(outside, target_is_directory=True)
        self.skill("experiment").unlink()
        self.skill("experiment").symlink_to(outside / "SKILL.md")
        self.skill("edited").unlink()
        self.skill("edited").symlink_to(outside / "missing")
        self.skill("stay").parent.rename(self.root / "saved-stay")
        self.skill("stay").parent.symlink_to(outside, target_is_directory=True)
        (self.skills / "profiles.json").unlink()
        (self.skills / "profiles.json").symlink_to(outside / "SKILL.md")
        (self.skills / "ec-lane-file").write_text("not a dir")
        self.assert_blocked("ec-lane-clean", "ec-lane-experiment/SKILL.md", "ec-lane-edited/SKILL.md",
                            "ec-lane-stay", "skills/profiles.json", "ec-lane-file")

    def test_output_root_symlink_is_not_traversed(self):
        self.skills.rename(self.root / "other")
        self.skills.symlink_to(self.root / "other", target_is_directory=True)
        self.doc("clean").unlink()
        self.assert_blocked("skills")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO support required")
    def test_fifo_on_orphan_and_wanted_path_cannot_hang_inspection(self):
        self.doc("clean").unlink()
        for path in (self.skill("clean"), self.skill("stay"), self.skills / "profiles.json"):
            path.unlink()
            os.mkfifo(path)
        self.assert_blocked("ec-lane-clean/SKILL.md", "ec-lane-stay/SKILL.md", "profiles.json")

    def test_hardlinked_file_cannot_overwrite_external_data(self):
        self.doc("stay").write_text("new payload")
        (self.root / "link").hardlink_to(self.skill("stay"))
        self.assert_blocked("ec-lane-stay/SKILL.md")


class ProjectionTests(unittest.TestCase):

    def test_every_catalog_lane_and_discipline_has_a_skill(self):
        catalog = json.loads((ROOT / "catalog.json").read_text(encoding="utf-8"))
        lane_ids = {entry["id"] for entry in catalog["lanes"] if entry.get("kind") == "lane"}
        discipline_ids = {entry["id"] for entry in catalog["disciplines"]}
        for lane in lane_ids:
            self.assertTrue(
                (SKILLS_DIR / f"ec-lane-{lane}" / "SKILL.md").is_file(),
                f"missing lane skill for {lane}",
            )
        for discipline in discipline_ids:
            self.assertTrue(
                (SKILLS_DIR / f"ec-discipline-{discipline}" / "SKILL.md").is_file(),
                f"missing discipline skill for {discipline}",
            )

    def test_frontmatter_is_valid_and_carries_triggers(self):
        for path in sorted(SKILLS_DIR.glob("ec-*/SKILL.md")):
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), f"missing frontmatter: {path}")
            header = text.split("---\n")[1]
            self.assertIn("name: ec-", header)
            self.assertIn("description: ", header)
            self.assertIn("Load when:", header, f"description lacks triggers: {path}")
            description_line = next(
                (line for line in header.splitlines() if line.startswith("description: ")), ""
            )
            self.assertTrue(description_line, f"missing description line: {path}")
            # The emitter promises a JSON string, a YAML-compatible scalar.
            # Substring checks alone accepted invalid `[ec-lane] ...` YAML.
            description = json.loads(description_line.removeprefix("description: "))
            self.assertIsInstance(description, str)
            self.assertIn("[ec-", description)
            self.assertIn("Load when:", description)

    def test_description_scalar_round_trips_yaml_sensitive_text(self):
        descriptions = [
            '[ec-discipline] Release: packages # not a comment',
            'Quotes "double", \'single\', and C:\\packages\\release',
            'First line\nname: injected\n---\nsecond line',
            'Tabs\tand carriage returns\r remain description content',
            'Unicode: Grüße → release \u2028 next \u2029 paragraph',
            'true',
            '*alias',
            '{mapping: value}',
        ]
        for description in descriptions:
            with self.subTest(description=description):
                header = bsp.skill_front_matter("ec-discipline-release-package", description)
                lines = header.splitlines()
                self.assertEqual(len(lines), 4, "description escaped its scalar")
                self.assertEqual(lines[0], "---")
                self.assertEqual(lines[1], "name: ec-discipline-release-package")
                self.assertEqual(lines[3], "---")
                self.assertEqual(
                    json.loads(lines[2].removeprefix("description: ")), description
                )

    def test_body_budget_enforced(self):
        for path in sorted(SKILLS_DIR.glob("ec-*/SKILL.md")):
            size = path.stat().st_size
            self.assertLessEqual(
                size,
                bsp.MAX_BODY_BYTES + 2_000,
                f"skill exceeds budget: {path} ({size} bytes)",
            )

    def profile_interface(self):
        return json.loads((SKILLS_DIR / "profiles.json").read_text(encoding="utf-8"))

    def test_profile_interface_schema_and_members(self):
        document = self.profile_interface()
        self.assertEqual(document["schema"], bsp.PROFILE_SCHEMA)
        # The one-release dotted-profile aliases from 0.11.0 (AK5774) are gone (AK6002).
        self.assertEqual(document["deprecated_aliases"], {})
        self.assertEqual(bsp.validate_profile_interface(document), [])
        profiles = document["profiles"]
        self.assertGreaterEqual(len(profiles), 20)
        for profile, members in profiles.items():
            self.assertIsInstance(members, list)
            self.assertTrue(members, f"empty profile: {profile}")
            for member in members:
                self.assertTrue(
                    (SKILLS_DIR / member / "SKILL.md").is_file(),
                    f"profile {profile} references missing skill {member}",
                )

    def test_projected_skill_names_follow_the_agent_skills_spec(self):
        # Pi warns on (and stricter harnesses may skip) names with dots (AK5774)
        for skill in sorted(SKILLS_DIR.glob("*/SKILL.md")):
            name = skill.parent.name
            with self.subTest(skill=name):
                self.assertRegex(name, SPEC_NAME)
                self.assertLessEqual(len(name), 64)
                front = skill.read_text(encoding="utf-8").split("---")[1]
                self.assertIn(f"\nname: {name}\n", front)

    def test_canonical_profile_names_follow_the_agent_skills_spec(self):
        document = self.profile_interface()
        for profile in document["profiles"]:
            self.assertRegex(profile, SPEC_NAME)
        for alias in document["deprecated_aliases"]:
            self.assertNotRegex(alias, SPEC_NAME, f"{alias} is spec-valid; no alias needed")

    def test_published_v1_profile_keys_are_preserved(self):
        baseline = set(json.loads(
            (ROOT / "tests" / "fixtures" / "skill-profile-v1-keys.json").read_text()
        ))
        document = self.profile_interface()
        current = set(document["profiles"])
        # A published key keeps resolving: canonical, or a deprecated alias of one (AK5774)
        for key in baseline:
            resolved = key if key in current else document["deprecated_aliases"].get(key)
            self.assertIn(resolved, current, f"published profile {key!r} no longer resolves")
        self.assertIn("ec-defaults", current)
        self.assertIn("ec-full", current)

    def test_lane_profile_includes_default_disciplines(self):
        profiles = self.profile_interface()["profiles"]
        self.assertIn("ec-py", profiles)
        for discipline in bsp.DEFAULT_DISCIPLINES:
            self.assertIn(
                f"ec-discipline-{discipline}", profiles["ec-py"],
                f"ec-py profile missing default discipline {discipline}",
            )
        self.assertIn("ec-lane-py", profiles["ec-py"])
        self.assertIn("ec-defaults", profiles)

    def test_deprecated_alias_fixture_is_accepted_with_repo_profile_diagnostic(self):
        document = copy.deepcopy(self.profile_interface())
        document["deprecated_aliases"] = {"ec-python": "ec-py"}
        fleet = ROOT / "tests" / "fixtures" / "skill-profile-fleet-alias"
        problems, warnings = bsp.validate_fleet_references(fleet, document)
        self.assertEqual(problems, [])
        self.assertEqual(len(warnings), 1)
        self.assertIn("repo=", warnings[0])
        self.assertIn("profile='ec-python'", warnings[0])
        self.assertIn("use 'ec-py'", warnings[0])

    def test_missing_profile_fails_closed_with_repo_profile_diagnostic(self):
        fleet = ROOT / "tests" / "fixtures" / "skill-profile-fleet-missing"
        problems, warnings = bsp.validate_fleet_references(fleet, self.profile_interface())
        self.assertEqual(warnings, [])
        self.assertEqual(len(problems), 1)
        self.assertIn("repo=", problems[0])
        self.assertIn("profile='ec-does-not-exist'", problems[0])
        self.assertIn("unknown profile", problems[0])

    def test_check_accepts_fleet_root_override(self):
        fleet = ROOT / "tests" / "fixtures" / "skill-profile-fleet-valid"
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--check", "--fleet-root", str(fleet)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"fleet={fleet}", result.stdout)


if __name__ == "__main__":
    unittest.main()
