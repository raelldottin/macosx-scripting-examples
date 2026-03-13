#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from enterprise_macos_ops.cli_support import require_macos
from enterprise_macos_ops.installer import (
    build_install_plan,
    build_install_request,
    mount_points_from_attach_plist,
    parse_team_identifier,
    select_application_bundle,
    sha256_for_file,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    source_group = parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--download-url", help="HTTPS URL of the DMG to download.")
    source_group.add_argument("--source-dmg", type=Path, help="Path to a local DMG.")
    parser.add_argument("--app-name", required=True, help="Application bundle name inside the DMG.")
    parser.add_argument("--expected-sha256", required=True, help="Expected SHA-256 checksum for the DMG.")
    parser.add_argument("--expected-team-id", help="Optional Apple Developer team identifier.")
    parser.add_argument("--install-path", type=Path, default=Path("/Applications"))
    parser.add_argument("--keep-download", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def download_dmg(url: str, destination: Path) -> None:
    with urllib.request.urlopen(url) as response, destination.open("wb") as handle:
        shutil.copyfileobj(response, handle)


def attach_dmg(dmg_path: Path) -> tuple[Path, ...]:
    result = subprocess.run(
        ["/usr/bin/hdiutil", "attach", "-nobrowse", "-plist", str(dmg_path)],
        check=True,
        capture_output=True,
    )
    return mount_points_from_attach_plist(result.stdout)


def detach_mounts(mount_points: tuple[Path, ...]) -> None:
    for mount_point in reversed(mount_points):
        subprocess.run(
            ["/usr/bin/hdiutil", "detach", str(mount_point)],
            check=True,
            capture_output=True,
        )


def validate_team_identifier(app_bundle: Path, expected_team_id: str) -> str:
    result = subprocess.run(
        ["/usr/bin/codesign", "-dv", "--verbose=4", str(app_bundle)],
        check=True,
        capture_output=True,
        text=True,
    )
    team_id = parse_team_identifier(result.stderr)
    if team_id != expected_team_id:
        raise RuntimeError(
            f"team identifier mismatch for {app_bundle}: expected {expected_team_id}, got {team_id}"
        )
    return team_id


def remove_existing_target(target: Path) -> None:
    if target.is_dir():
        shutil.rmtree(target)
    elif target.exists():
        target.unlink()


def main() -> int:
    args = parse_args()
    request = build_install_request(
        app_name=args.app_name,
        install_path=args.install_path,
        expected_sha256=args.expected_sha256,
        expected_team_id=args.expected_team_id,
        download_url=args.download_url,
        source_dmg=args.source_dmg,
        keep_download=args.keep_download,
        dry_run=args.dry_run,
    )
    plan = build_install_plan(request)

    require_macos("DMG deployment")
    with tempfile.TemporaryDirectory(prefix="macosx-scripting-examples-") as working_dir:
        working_path = Path(working_dir)
        dmg_path = request.source_dmg
        downloaded = False
        if request.download_url:
            dmg_path = working_path / "download.dmg"
            download_dmg(request.download_url, dmg_path)
            downloaded = True

        if dmg_path is None or not dmg_path.exists():
            raise SystemExit("DMG source was not found")

        actual_sha256 = sha256_for_file(dmg_path)
        if actual_sha256 != request.expected_sha256:
            raise SystemExit(
                f"checksum mismatch for {dmg_path}: expected {request.expected_sha256}, got {actual_sha256}"
            )

        output = {
            "plan": {
                "source_description": plan.source_description,
                "app_name": plan.app_name,
                "install_target": str(plan.install_target),
                "expected_sha256": plan.expected_sha256,
                "expected_team_id": plan.expected_team_id,
                "dry_run": plan.dry_run,
            },
            "downloaded": downloaded,
            "checksum_verified": True,
        }

        if request.dry_run:
            output["status"] = "planned"
            if downloaded and request.keep_download:
                request.install_path.mkdir(parents=True, exist_ok=True)
                retained_path = request.install_path / f"{request.app_name}.dmg"
                shutil.copy2(dmg_path, retained_path)
                output["retained_download"] = str(retained_path)
            print(json.dumps(output, indent=2, sort_keys=True))
            return 0

        mount_points = attach_dmg(dmg_path)
        try:
            app_bundle = select_application_bundle(mount_points, request.app_name)
            if request.expected_team_id:
                output["validated_team_id"] = validate_team_identifier(
                    app_bundle,
                    request.expected_team_id,
                )

            request.install_path.mkdir(parents=True, exist_ok=True)
            target = request.install_path / request.app_name
            remove_existing_target(target)
            subprocess.run(
                ["/usr/bin/ditto", str(app_bundle), str(target)],
                check=True,
                capture_output=True,
            )
            subprocess.run(
                ["/usr/bin/xattr", "-dr", "com.apple.quarantine", str(target)],
                check=False,
                capture_output=True,
            )
        finally:
            detach_mounts(mount_points)

        output["status"] = "installed"
        output["installed_path"] = str(request.install_path / request.app_name)
        print(json.dumps(output, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
