#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from enterprise_macos_ops.app_management import build_removal_plan
from enterprise_macos_ops.cli_support import require_macos


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-path", required=True, type=Path)
    parser.add_argument("--process-name", action="append", default=[])
    parser.add_argument("--support-path", action="append", default=[])
    parser.add_argument("--timeout-seconds", type=int, default=10)
    parser.add_argument("--preserve-user-data", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def path_exists(path: Path) -> bool:
    return path.expanduser().exists()


def remove_path(path: Path) -> None:
    expanded = path.expanduser()
    if expanded.is_dir():
        shutil.rmtree(expanded)
    elif expanded.exists():
        expanded.unlink()


def stop_processes(process_names: tuple[str, ...], timeout_seconds: int) -> None:
    require_macos("managed application removal")
    for process_name in process_names:
        subprocess.run(
            ["/usr/bin/pkill", "-x", process_name],
            check=False,
            capture_output=True,
        )
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        still_running = False
        for process_name in process_names:
            result = subprocess.run(
                ["/usr/bin/pgrep", "-x", process_name],
                check=False,
                capture_output=True,
                text=True,
            )
            if result.returncode == 0:
                still_running = True
                break
        if not still_running:
            return
        time.sleep(0.5)
    raise RuntimeError("timed out waiting for managed processes to stop")


def main() -> int:
    args = parse_args()
    plan = build_removal_plan(
        app_path=args.app_path,
        process_names=args.process_name,
        support_paths=args.support_path,
        dry_run=args.dry_run,
        preserve_user_data=args.preserve_user_data,
    )

    removed_paths: list[str] = []
    skipped_paths: list[str] = []

    if plan.process_names and not plan.dry_run:
        stop_processes(plan.process_names, args.timeout_seconds)

    targets = [plan.app_path]
    if not plan.preserve_user_data:
        targets.extend(plan.support_paths)

    for target in targets:
        if not path_exists(target):
            skipped_paths.append(str(target))
            continue
        if plan.dry_run:
            skipped_paths.append(str(target))
            continue
        remove_path(target)
        removed_paths.append(str(target))

    print(
        json.dumps(
            {
                "app_path": str(plan.app_path),
                "process_names": list(plan.process_names),
                "support_paths": [str(path) for path in plan.support_paths],
                "dry_run": plan.dry_run,
                "preserve_user_data": plan.preserve_user_data,
                "removed_paths": removed_paths,
                "skipped_paths": skipped_paths,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

