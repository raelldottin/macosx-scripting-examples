#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from enterprise_macos_ops.cli_support import read_fixture, require_macos
from enterprise_macos_ops.upgrade import evaluate_upgrade_readiness, parse_power_state


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-version", required=True)
    parser.add_argument("--installer-path", required=True, type=Path)
    parser.add_argument("--minimum-free-space-gb", type=float, default=35.0)
    parser.add_argument("--minimum-battery-percent", type=int, default=50)
    parser.add_argument("--free-space-gb", type=float, help="Override free space detection for testing.")
    parser.add_argument("--power-status-file", type=Path, help="Fixture file for pmset output.")
    parser.add_argument("--erase-install", action="store_true")
    parser.add_argument("--execute", action="store_true")
    return parser.parse_args()


def detect_power_state(power_status_file: Path | None) -> str:
    if power_status_file:
        return read_fixture(power_status_file)
    require_macos("upgrade planning")
    return subprocess.run(
        ["/usr/bin/pmset", "-g", "batt"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def detect_free_space(free_space_gb: float | None) -> float:
    if free_space_gb is not None:
        return free_space_gb
    return shutil.disk_usage("/").free / 1_000_000_000


def main() -> int:
    args = parse_args()
    power_state = parse_power_state(detect_power_state(args.power_status_file))
    plan = evaluate_upgrade_readiness(
        free_space_gb=detect_free_space(args.free_space_gb),
        minimum_free_space_gb=args.minimum_free_space_gb,
        power_state=power_state,
        minimum_battery_percent=args.minimum_battery_percent,
        installer_path=args.installer_path,
        erase_install=args.erase_install,
    )

    if args.execute:
        if not plan.ready:
            raise SystemExit("upgrade plan is blocked; resolve blockers before executing")
        require_macos("upgrade execution")
        subprocess.run(list(plan.command), check=True)

    print(
        json.dumps(
            {
                "target_version": args.target_version,
                "power_state": {
                    "power_source": power_state.power_source,
                    "battery_percent": power_state.battery_percent,
                    "charging": power_state.charging,
                },
                "ready": plan.ready,
                "checks": list(plan.checks),
                "blockers": list(plan.blockers),
                "command": list(plan.command),
                "executed": args.execute and plan.ready,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
