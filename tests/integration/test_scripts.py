from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable


def run_script(*arguments: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    return subprocess.run(
        [PYTHON, *arguments],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
        env=env,
    )


class ScriptIntegrationTests(unittest.TestCase):
    def test_collect_endpoint_inventory_with_fixtures(self) -> None:
        result = run_script(
            "scripts/collect_endpoint_inventory.py",
            "--fixture-dir",
            "tests/fixtures/inventory",
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["hostname"], "NY-MAC-0042")
        self.assertEqual(payload["network_interfaces"][0]["ipv4_addresses"][0], "10.10.20.x")

    def test_collect_network_diagnostics_with_fixture(self) -> None:
        result = run_script(
            "scripts/collect_network_diagnostics.py",
            "--fixture-file",
            "tests/fixtures/network_quality.json",
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["assessment"]["status"], "pass")
        self.assertEqual(payload["result"]["interface_name"], "en0")

    def test_assign_device_name_generates_next_candidate(self) -> None:
        result = run_script(
            "scripts/assign_device_name.py",
            "--prefix",
            "ny mac",
            "--existing-names-file",
            "tests/fixtures/device_names.txt",
        )
        payload = json.loads(result.stdout)
        self.assertEqual(payload["candidate_name"], "NY-MAC-0004")
        self.assertFalse(payload["applied"])

    def test_plan_macos_upgrade_reports_ready_with_fixtures(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            installer_root = Path(temp_dir) / "Install macOS Example.app" / "Contents" / "Resources"
            installer_root.mkdir(parents=True)
            startosinstall = installer_root / "startosinstall"
            startosinstall.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            result = run_script(
                "scripts/plan_macos_upgrade.py",
                "--target-version",
                "15.7.4",
                "--installer-path",
                str(installer_root.parents[1]),
                "--power-status-file",
                "tests/fixtures/power_status_ac.txt",
                "--free-space-gb",
                "75",
            )
        payload = json.loads(result.stdout)
        self.assertTrue(payload["ready"])
        self.assertFalse(payload["executed"])

    def test_remove_managed_application_removes_app_and_support_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            app_path = temp_path / "Applications" / "Example.app"
            support_path = temp_path / "Library" / "Application Support" / "Example"
            app_path.mkdir(parents=True)
            support_path.mkdir(parents=True)
            result = run_script(
                "scripts/remove_managed_application.py",
                "--app-path",
                str(app_path),
                "--support-path",
                str(support_path),
            )
            payload = json.loads(result.stdout)
            self.assertIn(str(app_path), payload["removed_paths"])
            self.assertIn(str(support_path), payload["removed_paths"])
            self.assertFalse(app_path.exists())
            self.assertFalse(support_path.exists())

    @unittest.skipUnless(platform.system() == "Darwin", "DMG deployment integration requires macOS")
    def test_deploy_dmg_application_installs_from_local_dmg(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            source_root = temp_path / "source"
            app_bundle = source_root / "Example.app" / "Contents"
            app_bundle.mkdir(parents=True)
            (app_bundle / "Info.plist").write_text(
                "<?xml version=\"1.0\" encoding=\"UTF-8\"?><plist version=\"1.0\"><dict></dict></plist>",
                encoding="utf-8",
            )
            dmg_path = temp_path / "Example.dmg"
            subprocess.run(
                [
                    "/usr/bin/hdiutil",
                    "create",
                    "-quiet",
                    "-srcfolder",
                    str(source_root),
                    str(dmg_path),
                ],
                check=True,
                capture_output=True,
            )
            checksum = hashlib.sha256(dmg_path.read_bytes()).hexdigest()
            install_root = temp_path / "Applications"
            result = run_script(
                "scripts/deploy_dmg_application.py",
                "--source-dmg",
                str(dmg_path),
                "--app-name",
                "Example.app",
                "--expected-sha256",
                checksum,
                "--install-path",
                str(install_root),
            )
            payload = json.loads(result.stdout)
            self.assertEqual(payload["status"], "installed")
            self.assertTrue((install_root / "Example.app").exists())


if __name__ == "__main__":
    unittest.main()
