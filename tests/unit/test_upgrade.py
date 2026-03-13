from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from enterprise_macos_ops.upgrade import evaluate_upgrade_readiness, parse_power_state


class UpgradeTests(unittest.TestCase):
    def test_parse_power_state_reads_ac_power_and_battery(self) -> None:
        state = parse_power_state(
            "Now drawing from 'AC Power'\n-InternalBattery-0\t83%; charging; present: true\n"
        )
        self.assertEqual(state.power_source, "AC Power")
        self.assertEqual(state.battery_percent, 83)
        self.assertTrue(state.charging)

    def test_evaluate_upgrade_readiness_returns_ready_when_prereqs_met(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            installer = Path(temp_dir) / "Install macOS Example.app" / "Contents" / "Resources"
            installer.mkdir(parents=True)
            (installer / "startosinstall").write_text("#!/bin/sh\n", encoding="utf-8")
            plan = evaluate_upgrade_readiness(
                free_space_gb=80.0,
                minimum_free_space_gb=35.0,
                power_state=parse_power_state(
                    "Now drawing from 'AC Power'\n-InternalBattery-0\t28%; charging; present: true\n"
                ),
                minimum_battery_percent=50,
                installer_path=installer.parents[1],
                erase_install=False,
            )
        self.assertTrue(plan.ready)
        self.assertEqual(plan.blockers, ())


if __name__ == "__main__":
    unittest.main()
