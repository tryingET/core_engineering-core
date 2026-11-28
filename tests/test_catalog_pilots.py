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
        # a grep floor counts `law x:` inside strings and misses indented laws: the pinned parser counts
        self.assertNotIn("grep -c '^law '", lane_doc + just_doc)
        self.assertIn("tools/laws.ts", lane_doc)
        self.assertIn("tools/laws.ts", just_doc)
        self.assertIn("status --porcelain --untracked-files=all", just_doc)  # edited compiler, same HEAD
        self.assertIn("+RTS --gpu on -RTS", just_doc)  # linked libnvrtc is no device proof
        self.assertIn("--frozen-lockfile", just_doc)  # advisory lint installed by deps, never bunx
        self.assertNotIn("bunx", lane_doc)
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

    def test_bend2_guards_fail_closed(self) -> None:
        """The addendum's tools/guards.py, run as written: purity and +RTS command-boundary controls."""
        import subprocess
        import tempfile

        just_doc = (REPO_ROOT / "src" / "engineering_core" / "lanes" / "engineering-bend2.justfile.md").read_text("utf-8")
        guards = re.search(r"\*\*tools/guards\.py:\*\*\n```python\n(.*?)```", just_doc, re.S).group(1)
        cases = {
            "clean": ("import Base\n", "./build/app +RTS --threads 1 -RTS\n", 0),
            "continued": ("import Base\n", "./build/app +RTS \\\n  --threads 1 -RTS\n", 0),
            "program-args": ("import Base\n", "./build/app --RTS --threads 4\n", 0),
            "other-program": ("import Base\n", "rg --threads 1 needle fixtures\n", 0),
            "bare": ("import Base\n", "./build/app --threads 4\n", 1),
            "bare-js": ("import Base\n", "X=1 bun dist/app.mjs --gpu=on\n", 1),
            "two-commands": ("import Base\n", "echo +RTS; ./build/app --threads 4\n", 1),
            "comment-and-string": ('# Keep @unsafe outside the pure core.\ndef s() -> String:\n  "@unsafe # import \\"x.c\\""\ndef c() -> Char:\n  \'"\'\n', "true\n", 0),
            "unsafe": ("@unsafe\n", "true\n", 1),
            "unsafe-after-char": ("def c() -> Char:\n  '#'\n@unsafe\n", "true\n", 1),
            "indented-foreign": ('def Native.get() -> IO(U32):\n  import "./worker.c"\n', "true\n", 1),
            "no-core": (None, "true\n", 1),
        }
        for name, (core, script, want) in cases.items():
            with tempfile.TemporaryDirectory() as tmp, self.subTest(name):
                root = Path(tmp)
                (root / "src").mkdir()
                (root / "tools").mkdir()
                (root / "tools" / "guards.py").write_text(guards, "utf-8")
                (root / "tools" / "run.sh").write_text(script, "utf-8")
                (root / "LAWS.bend").write_text("import Base\n", "utf-8")
                (root / "PROOF.bend").write_text("import Base\n", "utf-8")
                if core is not None:
                    (root / "src" / "demo-core.bend").write_text(core, "utf-8")
                run = subprocess.run([sys.executable, "tools/guards.py"], cwd=root, capture_output=True, text=True)
                self.assertEqual(run.returncode, want, run.stderr)


if __name__ == "__main__":
    unittest.main()
