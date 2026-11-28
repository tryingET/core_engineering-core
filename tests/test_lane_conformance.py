# ---
# summary: "Executable scenarios that install each registered lane's pinned tools and run its own gates on a fixture; opt-in because they need the lane toolchains."
# read_when:
#   - "Changing scripts/lane-conformance.py, its fixtures, or any lane's config blocks or Quality gates."
#   - "Wondering why these scenarios skip: set ENGINEERING_CORE_LANE_CONFORMANCE=1; release verify runs the harness directly."
# ---

from __future__ import annotations

import os
import shutil
import subprocess
import unittest

from test_lane_ts_configs import load_harness

ENABLED = os.environ.get("ENGINEERING_CORE_LANE_CONFORMANCE") == "1"


@unittest.skipUnless(ENABLED, "set ENGINEERING_CORE_LANE_CONFORMANCE=1 (needs lane toolchains); release verify runs it")
class LaneConformanceFeature(unittest.TestCase):
    """Feature: every lane's gates accept lane-conformant code and reject what they claim to reject."""

    def test_scenario_elixir_compile_banner_is_not_runtime_patch_evidence(self) -> None:
        harness = load_harness()
        doc = harness.LANES["elixir"].doc.read_text(encoding="utf-8")
        versions = dict(line.split() for line in harness.labeled_blocks(doc)[".tool-versions"].splitlines())
        otp = versions["erlang"]
        # Exercise the shipped command on one VM. Change only the expected patch, not
        # Elixir, the OTP major, the VM, the search path, or the compiler-target banner.
        argv = dict(harness.quality_gates(doc))["toolchain"]
        exact = subprocess.run(argv, capture_output=True, text=True, check=False)
        self.assertEqual(exact.returncode, 0, exact.stdout + exact.stderr)
        newer = otp.rsplit(".", 1)[0] + "." + str(int(otp.rsplit(".", 1)[1]) + 1)
        wrong = subprocess.run((*argv[:-1], argv[-1].replace(f'pin = "{otp}"', f'pin = "{newer}"')),
                               capture_output=True, text=True, check=False)
        self.assertNotEqual(wrong.returncode, 0)
        self.assertIn(f"expected runtime OTP {newer}, got {otp}", wrong.stderr)

    def test_scenario_each_lane_passes_conformant_code_and_rejects_its_probes(self) -> None:
        harness = load_harness()
        for lane_id, lane in sorted(harness.LANES.items()):
            with self.subTest(lane=lane_id):
                missing = [tool for tool in lane.tools if shutil.which(tool) is None]
                self.assertFalse(missing, f"ENGINEERING_CORE_LANE_CONFORMANCE=1 but {lane_id} needs {missing}")
                # Given the lane configs installed with their pinned tools
                report = harness.run_lane(lane)
                # Then every gate passes conformant code without diagnostics
                self.assertTrue(report.passes, report.render())
                self.assertTrue(all(result.ok for result in report.passes), report.render())
                # And every probe fails its gate with the expected diagnostic, proving the config was loaded
                self.assertTrue(report.probes, report.render())
                self.assertTrue(all(result.ok for result in report.probes), report.render())


if __name__ == "__main__":
    unittest.main()
