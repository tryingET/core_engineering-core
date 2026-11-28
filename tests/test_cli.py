# ---
# summary: "Exercises CLI listing, retrieval, recommendation, planning, explanation, catalog compatibility, adoption output, and safe evidence handling."
# read_when:
#   - "Changing engineering-core commands, catalog-backed CLI surfaces, plan diagnostics, renderers, release metadata, or input safety."
# ---

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from engineering_core import __version__
from engineering_core.adoption_render import md_table
from engineering_core.catalog import parse_catalog
from engineering_core.cli import DISCIPLINES, LANES, TEMPLATES, main


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str) -> str:
        stdout = io.StringIO()
        with patch.object(sys, "argv", ["engineering-core", *args]), redirect_stdout(stdout):
            main()
        return stdout.getvalue()

    def test_list(self) -> None:
        output = self.run_cli("list")
        self.assertEqual(output.splitlines(), list(LANES))
        self.assertIn("ts", output)
        self.assertIn("common-lisp", output.splitlines())
        self.assertIn("kotlin", output.splitlines())
        self.assertIn("kotlin-android", output.splitlines())

    def test_list_disciplines(self) -> None:
        output = self.run_cli("list-disciplines")
        self.assertEqual(output.splitlines(), list(DISCIPLINES))
        self.assertIn("validation", output)
        for discipline in (
            "service-api",
            "ai-ml",
            "performance",
            "release-package",
            "data-governance",
            "domain-modeling",
            "design-patterns",
        ):
            self.assertIn(discipline, output.splitlines())

    def test_show_ts(self) -> None:
        output = self.run_cli("show", "ts", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("TypeScript engineering lane", output)

    def test_show_ts_frontend(self) -> None:
        output = self.run_cli("show", "ts-frontend", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Frontend Application Addendum", output)

    def test_show_rust_build_graph(self) -> None:
        output = self.run_cli("show", "rust-build-graph", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Rust Lane — Build Graph Acceleration Addendum", output)
        self.assertIn("Cargo remains", output)

    def test_show_common_lisp(self) -> None:
        output = self.run_cli("show", "common-lisp", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Common Lisp lane", output)
        self.assertIn("asdf:test-system", output)
        self.assertIn("Language extension is a first-class design option", output)
        self.assertIn("redefining a macro does not rewrite functions", output)
        self.assertIn("prefer `defclass`", output)
        self.assertIn("The Art of the Metaobject Protocol", output)

    def test_show_kotlin_and_android_addendum(self) -> None:
        output = self.run_cli("show", "kotlin", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Kotlin lane", output)
        self.assertIn("--dependency-verification strict", output)
        self.assertIn("dep-viz: not covered (Gradle)", output)
        output = self.run_cli("show", "kotlin-android", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Android and Jetpack Compose addendum", output)
        self.assertIn("robolectric.offline", output)

    def test_show_discipline_validation(self) -> None:
        output = self.run_cli("show-discipline", "validation", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Discipline — Validation", output)

    def test_show_discipline_readme_prints_overview(self) -> None:
        output = self.run_cli("show-discipline", "README", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Engineering Core Disciplines", output)

    def test_show_discipline_build_graph(self) -> None:
        output = self.run_cli("show-discipline", "build-graph-acceleration", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Discipline — Build Graph Acceleration", output)
        self.assertIn("Buck2", output)
        self.assertIn("Bazel", output)

    def test_show_new_disciplines(self) -> None:
        expected = {
            "service-api": "Discipline — Service/API",
            "ai-ml": "Discipline — AI/ML",
            "performance": "Discipline — Performance",
            "release-package": "Discipline — Release and Package",
            "data-governance": "Discipline — Data Governance",
            "domain-modeling": "Discipline — Domain Modeling",
            "design-patterns": "Discipline — Design Patterns",
        }
        for discipline, heading in expected.items():
            with self.subTest(discipline=discipline):
                output = self.run_cli("show-discipline", discipline, "--repo-root", str(REPO_ROOT), "--prefer-repo")
                self.assertIn(heading, output)

    def test_design_patterns_lists_sixty_three_numbered_patterns(self) -> None:
        output = self.run_cli("show-discipline", "design-patterns", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        numbered_patterns = [line for line in output.splitlines() if line and line[0].isdigit() and ". **" in line]
        self.assertEqual(len(numbered_patterns), 63)
        self.assertIn("24. **Actor**", output)
        self.assertIn("63. **Policy Object**", output)

    def test_data_domain_docs_link_to_ak_architecture_with_wikilinks(self) -> None:
        convergence_link = (
            "[[~/ai-society/softwareco/owned/agent-kernel/docs/project/"
            "ai-society-convergence-architecture.md|AI Society Convergence Architecture]]"
        )
        vocabulary_link = (
            "[[~/ai-society/softwareco/owned/agent-kernel/docs/project/"
            "2026-04-25-layer-12-operator-vocabulary-boundary.md|Layer-12 Operator Vocabulary Boundary]]"
        )
        for discipline in ("data-governance", "domain-modeling"):
            with self.subTest(discipline=discipline):
                output = self.run_cli("show-discipline", discipline, "--repo-root", str(REPO_ROOT), "--prefer-repo")
                self.assertIn(convergence_link, output)
                self.assertIn(vocabulary_link, output)

    def test_catalog_disciplines_match_cli_and_files(self) -> None:
        catalog = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
        catalog_ids = [entry["id"] for entry in catalog["disciplines"]]
        self.assertEqual(catalog_ids, list(DISCIPLINES))
        for discipline in DISCIPLINES:
            self.assertTrue((REPO_ROOT / "src" / "engineering_core" / "disciplines" / f"{discipline}.md").exists())

    def test_catalog_lanes_match_cli_and_files(self) -> None:
        catalog = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
        pilots = json.loads((REPO_ROOT / "catalog.pilots.json").read_text(encoding="utf-8"))
        catalog_ids = [entry["id"] for entry in catalog["lanes"] + pilots.get("lanes", [])]
        self.assertEqual(catalog_ids, list(LANES))
        for entry in catalog["lanes"]:
            self.assertTrue((REPO_ROOT / entry["path"]).exists())

    def test_packaged_catalog_disciplines_match_repo_catalog(self) -> None:
        repo_catalog = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
        package_catalog = json.loads((REPO_ROOT / "src" / "engineering_core" / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(repo_catalog["disciplines"], package_catalog["disciplines"])
        self.assertEqual(repo_catalog["profiles"], package_catalog["profiles"])
        self.assertEqual(repo_catalog["lanes"], package_catalog["lanes"])

    def test_overview(self) -> None:
        output = self.run_cli("overview", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Engineering Core Disciplines", output)

    def test_catalog(self) -> None:
        output = self.run_cli("catalog", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn('"name": "engineering-core"', output)
        self.assertIn('"profiles"', output)

    def test_list_profiles(self) -> None:
        output = self.run_cli("list-profiles", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("browser-app", output.splitlines())
        self.assertIn("agent-interaction", output.splitlines())

    def test_list_templates(self) -> None:
        output = self.run_cli("list-templates")
        self.assertEqual(output.splitlines(), list(TEMPLATES))
        self.assertIn("engineering-local", output)

    def test_show_template(self) -> None:
        output = self.run_cli("show-template", "validation-tier-map", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Validation Tier Map", output)

    def test_show_repo_loop_validation_template(self) -> None:
        output = self.run_cli("show-template", "repo-loop-validation", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("Repo Loop Validation Contract v1", output)
        self.assertIn("loop-landing-check", output)
        self.assertIn("Loop command output contract", output)
        self.assertIn("result: `passed`, `failed`, `blocked`, `diagnostic`, or `not-run`", output)
        self.assertIn("Do not claim semantic completion", output)

    def test_template_path(self) -> None:
        output = self.run_cli("template-path", "engineering-local", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertEqual(output.strip(), str(REPO_ROOT / "templates" / "engineering.local.template.md"))

    def test_recommend(self) -> None:
        output = self.run_cli("recommend", "browser-app", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("# engineering-core recommendation: browser-app", output)
        self.assertIn("ts-frontend", output)
        self.assertIn("accessibility", output)

    def test_recommend_agent_interaction_has_no_lane_and_exact_disciplines(self) -> None:
        output = self.run_cli("recommend", "agent-interaction", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertEqual(
            output,
            "# engineering-core recommendation: agent-interaction\n"
            "\nLanes/addenda:\n"
            "- <select language lane(s) from repo implementation language>\n"
            "\nDisciplines:\n"
            "- validation\n"
            "- testing\n"
            "- security-privacy\n"
            "- observability\n"
            "- local-first-data\n"
            "- specification-and-dsls\n"
            "- documentation\n",
        )
        catalog = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
        profile = next(item for item in catalog["profiles"] if item["id"] == "agent-interaction")
        self.assertEqual(profile["lanes"], [])

    def test_recommend_repo_prefers_policy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            policy_dir = repo / "policy"
            policy_dir.mkdir()
            (policy_dir / "engineering-lane.json").write_text(
                json.dumps(
                    {
                        "engineering_core": {
                            "lanes": [{"lane": "ts"}, {"lane": "ts-frontend"}],
                            "disciplines": ["validation", "accessibility"],
                        }
                    }
                ),
                encoding="utf-8",
            )
            output = self.run_cli("recommend", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertIn("# engineering-core recommendation: repo:", output)
        self.assertIn("ts-frontend", output)
        self.assertIn("accessibility", output)

    def test_plan_is_stable_advisory_and_resolves_addendum_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "policy").mkdir()
            (repo / "policy" / "engineering-lane.json").write_text(json.dumps({"engineering_core": {"lanes": ["ts-frontend"], "disciplines": ["validation"]}}), encoding="utf-8")
            args = ("plan", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo")
            first = self.run_cli(*args)
            second = self.run_cli(*args)
        self.assertEqual(first, second)
        plan = json.loads(first)
        self.assertEqual(plan["schema"], "engineering-plan-v1")
        self.assertEqual(plan["authority"]["mode"], "advisory")
        self.assertIn("ts", [item["id"] for item in plan["selections"]])
        self.assertTrue(any(item["code"] == "required-selection-missing" for item in plan["diagnostics"]))

    def test_plan_preserves_malformed_unknown_and_contradictory_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "policy").mkdir()
            policy = repo / "policy" / "engineering-lane.json"
            policy.write_text('{"lane": "py", "engineering_core": {"lane": "ts", "disciplines": ["future-rule"]}}', encoding="utf-8")
            plan = json.loads(self.run_cli("plan", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo"))
            self.assertEqual(plan["status"], "incomplete")
            self.assertTrue(any(item["code"] == "policy-contradiction" for item in plan["diagnostics"]))
            self.assertEqual(plan["unknowns"][0]["id"], "future-rule")
            policy.write_text("{bad", encoding="utf-8")
            malformed = json.loads(self.run_cli("plan", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo"))
        self.assertTrue(any(item["code"] == "policy-malformed" for item in malformed["diagnostics"]))

    def test_explain_has_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "pyproject.toml").write_text("[project]\nname='fixture'\n", encoding="utf-8")
            explanation = json.loads(self.run_cli("explain", "py", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo"))
        self.assertTrue(explanation["found"])
        self.assertEqual(explanation["selections"][0]["provenance"][0]["path"], "pyproject.toml")

    def test_scan_adoption_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            scope = Path(tmp)
            repo = scope / "service"
            repo.mkdir()
            (repo / ".git").mkdir()
            output = self.run_cli(
                "scan-adoption",
                "--scope",
                str(scope),
                "--format",
                "json",
                "--repo-root",
                str(REPO_ROOT),
                "--prefer-repo",
            )
        scan = json.loads(output)
        self.assertEqual(scan["summary"]["total"], 1)
        self.assertEqual(scan["records"][0]["status"], "missing")

    def test_markdown_renderer_escapes_untrusted_table_content(self) -> None:
        record = {
            "scope": "/tmp/a|b", "path": "x|y", "name": "bad\n| heading", "kind": "repo",
            "status": "missing", "semantic_status": "ok", "has_legacy_doc": False,
            "has_legacy_policy": False, "has_catalog_command": False,
            "has_list_disciplines_command": False, "has_list_templates_command": False,
            "notes": ["inject|\n# heading"], "lanes": [], "lane_status": None,
            "disciplines": [], "has_engineering_policy": False,
            "has_engineering_doc": False, "has_justfile": False,
        }
        output = md_table([record])
        self.assertIn("\\|", output)
        self.assertNotIn("\n# heading", output)

    def test_show_all_for_prints_lane_and_disciplines(self) -> None:
        output = self.run_cli(
            "show-all-for",
            "ts",
            "--with",
            "validation",
            "testing",
            "--repo-root",
            str(REPO_ROOT),
            "--prefer-repo",
        )
        self.assertIn("TypeScript engineering lane", output)
        self.assertIn("Discipline — Validation", output)
        self.assertIn("Discipline — Testing", output)

    def test_path(self) -> None:
        output = self.run_cli("path", "ts", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertEqual(output.strip(), str(REPO_ROOT / "lanes" / "engineering-ts.md"))

    def test_common_lisp_path(self) -> None:
        output = self.run_cli("path", "common-lisp", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertEqual(output.strip(), str(REPO_ROOT / "lanes" / "engineering-common-lisp.md"))

    def test_kotlin_android_path(self) -> None:
        output = self.run_cli("path", "kotlin-android", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertEqual(output.strip(), str(REPO_ROOT / "lanes" / "engineering-kotlin.android.md"))

    def test_discipline_path(self) -> None:
        output = self.run_cli("discipline-path", "validation", "--repo-root", str(REPO_ROOT), "--prefer-repo")
        self.assertEqual(output.strip(), str(REPO_ROOT / "disciplines" / "validation.md"))

    def test_catalog_has_machine_readable_metadata(self) -> None:
        catalog = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
        for collection in ("lanes", "disciplines", "templates"):
            for entry in catalog[collection]:
                with self.subTest(collection=collection, entry=entry["id"]):
                    self.assertIn("kind", entry)
                    self.assertIn("category", entry)
                    self.assertIn("file", entry)
                    self.assertIn("description", entry)

    def test_v05_catalog_protocols_remain_compatible(self) -> None:
        raw = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
        raw["version"] = "0.5.0"
        raw["protocols"].pop("evidence_receipt")
        raw["protocols"].pop("recommendation_disposition")
        raw["protocols"].pop("evidence_reconciliation")
        parsed = parse_catalog(raw)
        self.assertEqual(parsed.protocols.evidence_receipt, "engineering-evidence-receipt-v1")
        self.assertEqual(parsed.protocols.evidence_reconciliation, "engineering-evidence-reconciliation-v1")

    def test_version_matches_catalogs(self) -> None:
        root_catalog = json.loads((REPO_ROOT / "catalog.json").read_text(encoding="utf-8"))
        package_catalog = json.loads((REPO_ROOT / "src" / "engineering_core" / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(root_catalog["version"], __version__)
        self.assertEqual(package_catalog["version"], __version__)

    def test_no_legacy_cli_or_import_aliases(self) -> None:
        pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('engineering-core = "engineering_core.cli:main"', pyproject)
        self.assertNotIn('tech-stack-core', pyproject)
        self.assertFalse((REPO_ROOT / "src" / "tech_stack_core").exists())

    def test_version_matches_current_release(self) -> None:
        self.assertEqual(__version__, "0.13.0")

    def test_self_adoption_uses_current_portable_immutable_release(self) -> None:
        commit = "27ff32a529b6da6b27051e97fdb1d95a0a9be4ae"
        repository = "https://github.com/tryingET/core_engineering-core"
        source = f"git+{repository}.git@{commit}"
        policy = json.loads((REPO_ROOT / "policy" / "engineering-lane.json").read_text(encoding="utf-8"))["engineering_core"]

        self.assertEqual(policy["repository"], repository)
        self.assertEqual(policy["ref"], "v0.12.2")
        self.assertEqual(
            policy["release_pin"],
            {"kind": "git-commit", "ref": "v0.12.2", "resolved_commit": commit, "source": source},
        )
        for key in ("catalog_command", "list_disciplines_command", "list_templates_command", "command"):
            self.assertIn(source, policy[key])
            self.assertNotIn("git+file", policy[key])

    def test_packaged_adoption_examples_keep_the_released_prior_pin(self) -> None:
        commit = "27ff32a529b6da6b27051e97fdb1d95a0a9be4ae"
        source = f"git+https://github.com/tryingET/core_engineering-core.git@{commit}"
        root_template = (REPO_ROOT / "templates" / "engineering.local.template.md").read_text(encoding="utf-8")
        package_template = (REPO_ROOT / "src" / "engineering_core" / "templates" / "engineering.local.template.md").read_text(encoding="utf-8")
        self.assertEqual(root_template, package_template)
        self.assertIn(source, root_template)
        self.assertIn("v0.12.2", root_template)
        self.assertIn("## Local self-development only", root_template)
        self.assertIn("workspace-local-unpinned", root_template)
        self.assertIn("uv tool -n run --from .", root_template)

        adoption = (REPO_ROOT / "docs" / "adoption.md").read_text(encoding="utf-8")
        self.assertIn(source, adoption)
        self.assertIn("v0.12.2", adoption)
        self.assertIn("For explicitly local self-development", adoption)

    def test_plan_rejects_symlink_and_oversized_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            outside = repo.parent / (repo.name + "-outside.json")
            outside.write_text('{"dependencies":{"react":"latest"}}')
            (repo / "package.json").symlink_to(outside)
            (repo / "pyproject.toml").write_bytes(b"x" * 1_048_577)
            try:
                plan = json.loads(self.run_cli("plan", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo"))
            finally:
                outside.unlink(missing_ok=True)
        self.assertEqual(plan["status"], "incomplete")
        codes = {item["code"] for item in plan["diagnostics"]}
        self.assertIn("file-symlink-rejected", codes)
        self.assertIn("file-budget-exceeded", codes)
        self.assertFalse(any(item["path"] == "package.json" for item in plan["evidence"]))

    def test_plan_rejects_symlinked_parent_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            outside = Path(tmp) / "outside"
            repo.mkdir()
            outside.mkdir()
            (outside / "engineering-lane.json").write_text('{"lane":"py"}')
            (repo / "policy").symlink_to(outside, target_is_directory=True)
            plan = json.loads(self.run_cli("plan", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo"))
        self.assertEqual(plan["status"], "incomplete")
        self.assertTrue(any(item["code"] == "file-symlink-rejected" and item["path"] == "policy/engineering-lane.json" for item in plan["diagnostics"]))
        self.assertFalse(any(item["path"] == "policy/engineering-lane.json" for item in plan["evidence"]))

    def test_plan_rejects_special_files_without_blocking(self) -> None:
        if not hasattr(os, "mkfifo"):
            self.skipTest("FIFO unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            os.mkfifo(repo / "package.json")
            plan = json.loads(self.run_cli("plan", "--repo", str(repo), "--repo-root", str(REPO_ROOT), "--prefer-repo"))
        self.assertEqual(plan["status"], "incomplete")
        self.assertTrue(any(item["code"] == "file-not-regular" for item in plan["diagnostics"]))

    def test_plan_rejects_parent_traversal_atomically(self) -> None:
        stdout = io.StringIO()
        with (
            patch.object(sys, "argv", ["engineering-core", "plan", "--repo", "../../etc/passwd", "--repo-root", str(REPO_ROOT)]),
            redirect_stdout(stdout),
            self.assertRaises(SystemExit) as ctx,
        ):
            main()
        self.assertNotEqual(ctx.exception.code, 0)
        self.assertEqual(stdout.getvalue(), "")

    def test_plan_rejects_non_directory_atomically(self) -> None:
        with tempfile.NamedTemporaryFile() as handle:
            stdout = io.StringIO()
            with (
                patch.object(sys, "argv", ["engineering-core", "plan", "--repo", handle.name, "--repo-root", str(REPO_ROOT)]),
                redirect_stdout(stdout),
                self.assertRaises(SystemExit) as ctx,
            ):
                main()
            self.assertNotEqual(ctx.exception.code, 0)
            self.assertEqual(stdout.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
