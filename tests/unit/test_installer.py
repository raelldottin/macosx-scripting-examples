from __future__ import annotations

import plistlib
import tempfile
import unittest
from pathlib import Path

from enterprise_macos_ops.installer import (
    build_install_request,
    mount_points_from_attach_plist,
    parse_team_identifier,
    select_application_bundle,
)


class InstallerTests(unittest.TestCase):
    def test_build_install_request_requires_exactly_one_source(self) -> None:
        with self.assertRaises(ValueError):
            build_install_request(
                app_name="Example.app",
                install_path="/Applications",
                expected_sha256="a" * 64,
                expected_team_id=None,
                download_url="https://example.invalid/app.dmg",
                source_dmg="/tmp/app.dmg",
                keep_download=False,
                dry_run=True,
            )

    def test_mount_points_from_attach_plist_reads_all_entities(self) -> None:
        plist_bytes = plistlib.dumps(
            {
                "system-entities": [
                    {"mount-point": "/Volumes/Example"},
                    {"mount-point": "/Volumes/Second"},
                ]
            }
        )
        self.assertEqual(
            mount_points_from_attach_plist(plist_bytes),
            (Path("/Volumes/Example"), Path("/Volumes/Second")),
        )

    def test_parse_team_identifier_extracts_value(self) -> None:
        self.assertEqual(
            parse_team_identifier("Executable=/Applications/Example.app\nTeamIdentifier=ABCDE12345\n"),
            "ABCDE12345",
        )

    def test_select_application_bundle_finds_nested_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            mount_point = Path(temp_dir) / "Example"
            nested_app = mount_point / "Installers" / "Example.app"
            nested_app.mkdir(parents=True)
            selected = select_application_bundle((mount_point,), "Example.app")
            self.assertEqual(selected, nested_app)


if __name__ == "__main__":
    unittest.main()

