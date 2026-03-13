from __future__ import annotations

import hashlib
import plistlib
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


@dataclass(frozen=True, slots=True)
class InstallRequest:
    app_name: str
    install_path: Path
    expected_sha256: str
    expected_team_id: str | None
    download_url: str | None
    source_dmg: Path | None
    keep_download: bool
    dry_run: bool


@dataclass(frozen=True, slots=True)
class InstallPlan:
    source_description: str
    app_name: str
    install_target: Path
    expected_sha256: str
    expected_team_id: str | None
    dry_run: bool


def build_install_request(
    *,
    app_name: str,
    install_path: str | Path,
    expected_sha256: str,
    expected_team_id: str | None,
    download_url: str | None,
    source_dmg: str | Path | None,
    keep_download: bool,
    dry_run: bool,
) -> InstallRequest:
    normalized_sha256 = expected_sha256.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", normalized_sha256):
        raise ValueError("expected_sha256 must be a 64-character hexadecimal SHA-256 digest")

    if bool(download_url) == bool(source_dmg):
        raise ValueError("exactly one of download_url or source_dmg must be provided")

    if download_url:
        parsed = urlparse(download_url)
        if parsed.scheme != "https":
            raise ValueError("download_url must use HTTPS")

    return InstallRequest(
        app_name=app_name.strip(),
        install_path=Path(install_path).expanduser(),
        expected_sha256=normalized_sha256,
        expected_team_id=expected_team_id.strip() if expected_team_id else None,
        download_url=download_url,
        source_dmg=Path(source_dmg).expanduser() if source_dmg else None,
        keep_download=keep_download,
        dry_run=dry_run,
    )


def build_install_plan(request: InstallRequest) -> InstallPlan:
    source_description = request.download_url or str(request.source_dmg)
    return InstallPlan(
        source_description=source_description,
        app_name=request.app_name,
        install_target=request.install_path / request.app_name,
        expected_sha256=request.expected_sha256,
        expected_team_id=request.expected_team_id,
        dry_run=request.dry_run,
    )


def sha256_for_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def mount_points_from_attach_plist(plist_bytes: bytes) -> tuple[Path, ...]:
    payload = plistlib.loads(plist_bytes)
    entities = payload.get("system-entities", [])
    mount_points = []
    for entity in entities:
        mount_point = entity.get("mount-point")
        if mount_point:
            mount_points.append(Path(mount_point))
    return tuple(mount_points)


def select_application_bundle(mount_points: tuple[Path, ...], app_name: str) -> Path:
    for mount_point in mount_points:
        direct_match = mount_point / app_name
        if direct_match.exists():
            return direct_match
        recursive_matches = sorted(mount_point.rglob(app_name))
        if recursive_matches:
            return recursive_matches[0]
    raise FileNotFoundError(f"unable to find {app_name} inside mounted DMG")


def parse_team_identifier(codesign_output: str) -> str | None:
    match = re.search(r"TeamIdentifier=(\S+)", codesign_output)
    if match:
        return match.group(1)
    return None

