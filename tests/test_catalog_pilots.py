from __future__ import annotations

import io
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from engineering_core.adoption import apply_plan, plan_init
from engineering_core.adoption_scan import build_scan
from engineering_core.catalog_model import (
    collection_ids,
    load_catalog,
    validate_catalog,
)
from engineering_core.cli import main


class CatalogPilotTests(unittest.TestCase):
    def setUp(self) -> None:
        self.catalog = load_catalog(REPO_ROOT, prefer_repo=True)

    def run_cli(self, *args: str) -> str:
        stdout = io.StringIO()
        with patch.object(sys, "argv", ["engineering-core", *args]), redirect_stdout(stdout):
            main()
        return stdout.getvalue()

    def test_pilot_overlay_is_projected_and_valid(self) -> None:
        source = REPO_ROOT / "src" / "engineering_core" / "catalog.pilots.json"
        projection = REPO_ROOT / "catalog.pilots.json"
        self.assertEqual(source.read_bytes(), projection.read_bytes())
        self.assertEqual(
            validate_catalog(self.catalog, repo_root=REPO_ROOT, check_paths=True),
            [],
        )

    def test_pilot_ids_are_visible_through_catalog_driven_cli(self) -> None:
        lanes = collection_ids(self.catalog, "lanes")
        templates = collection_ids(self.catalog, "templates")
        self.assertIn("ts-ultracite-pilot", lanes)
        self.assertIn("ts-evidence-safety", lanes)
        self.assertIn("monkeyc", lanes)
        self.assertIn("bend2", lanes)
        self.assertIn("typescript-quality-pilot", templates)
        listed = self.run_cli("list")
        self.assertIn("ts-ultracite-pilot", listed)
        self.assertIn("bend2", listed)
        self.assertIn("typescript-quality-pilot", self.run_cli("list-templates"))

    def test_profiles_close_lane_and_discipline_requirements(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plan = plan_init(
                Path(tmp),
                self.catalog,
                profile="typescript-high-assurance",
            )
        self.assertIn("ts", plan.lanes)
        self.assertIn("ts-evidence-safety", plan.lanes)
        self.assertIn("specification-and-dsls", plan.disciplines)
        self.assertIn("security-privacy", plan.disciplines)

    def test_pilot_docs_and_template_are_retrievable(self) -> None:
        self.assertIn(
            "Ultracite pilot addendum",
            self.run_cli("show", "ts-ultracite-pilot", "--repo-root", str(REPO_ROOT), "--prefer-repo"),
        )
        self.assertIn(
            "evidence-safety addendum",
            self.run_cli("show", "ts-evidence-safety", "--repo-root", str(REPO_ROOT), "--prefer-repo"),
        )
        self.assertIn(
            "# Bend 2 lane (pilot)",
            self.run_cli("show", "bend2", "--repo-root", str(REPO_ROOT), "--prefer-repo"),
        )
        self.assertIn(
            "TypeScript Quality Pilot",
            self.run_cli("show-template", "typescript-quality-pilot", "--repo-root", str(REPO_ROOT), "--prefer-repo"),
        )

    def test_bend2_pilot_init_and_scan_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / ".git").mkdir()
            plan = plan_init(
                repo,
                self.catalog,
                lanes=["bend2"],
                disciplines=["validation", "testing", "security-privacy", "documentation", "dependency-governance"],
            )
            self.assertEqual(plan.conflicts, [])
            self.assertEqual(plan.lanes, ["bend2"])
            apply_plan(plan)
            scan = build_scan(
                [repo],
                include_scope_root=True,
                catalog=self.catalog,
                max_repositories=5,
            )
        records = scan["records"]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["status"], "adopted")
        self.assertEqual(records[0]["lanes"], ["bend2"])

    def test_bend2_pilot_lane_contracts_and_skill_budget(self) -> None:
        lane_doc = (REPO_ROOT / "src" / "engineering_core" / "lanes" / "engineering-bend2.md").read_text("utf-8")
        just_doc = (REPO_ROOT / "src" / "engineering_core" / "lanes" / "engineering-bend2.justfile.md").read_text("utf-8")
        skill_doc = (REPO_ROOT / "skills" / "ec-lane-bend2" / "SKILL.md").read_text("utf-8")

        self.assertNotIn("projected skill truncated", skill_doc)
        self.assertIn("2.0.40", lane_doc)
        self.assertIn("624dd9f4607cd29b0871a9b96d413bfb11e92f52", lane_doc)
        self.assertIn("4.34.0", lane_doc)
        self.assertIn("#ifdef CID(", lane_doc)
        self.assertIn("grep -c '^law ' LAWS.bend", lane_doc)
        self.assertIn("grep -c '^law ' LAWS.bend", just_doc)
        self.assertIn("MemoryMax=", lane_doc)
        self.assertIn("MemorySwapMax=0", lane_doc)
        self.assertIn("docs/content-lifecycle.md#pilot-to-stable", lane_doc)
        self.assertIn("case 1n+p:", lane_doc)
        self.assertNotIn("case 1n + p:", lane_doc)

        rts_span = re.compile(r"\+RTS\b(?:(?!-RTS\b)[^`])*(?:-RTS\b)?")
        bare_rts_flag = re.compile(r"(?:\./\S+|bun\s+\S+)\s+--(threads|gpu)\b")
        for doc_name, text in (("engineering-bend2.md", lane_doc), ("engineering-bend2.justfile.md", just_doc)):
            for lineno, line in enumerate(text.splitlines(), 1):
                if "Bare `" in line or "Falsifier" in line:
                    continue
                cleaned = rts_span.sub("", line)
                self.assertIsNone(
                    bare_rts_flag.search(cleaned),
                    f"{doc_name}:{lineno} invokes --threads/--gpu outside +RTS ... -RTS: {line}",
                )


if __name__ == "__main__":
    unittest.main()
