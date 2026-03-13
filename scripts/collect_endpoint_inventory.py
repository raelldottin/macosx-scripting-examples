#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from enterprise_macos_ops.cli_support import read_fixture, require_macos, run_command
from enterprise_macos_ops.inventory import build_inventory_record, inventory_record_to_dict


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fixture-dir",
        type=Path,
        help="Read inventory inputs from a fixture directory instead of live macOS commands.",
    )
    parser.add_argument(
        "--include-network-addresses",
        action="store_true",
        help="Include raw IPv4 addresses instead of redacting the last octet.",
    )
    return parser.parse_args()


def load_inputs(fixture_dir: Path | None) -> dict[str, str]:
    if fixture_dir:
        return {
            "computer_name": read_fixture(fixture_dir / "computer_name.txt"),
            "console_user": read_fixture(fixture_dir / "console_user.txt"),
            "product_version": read_fixture(fixture_dir / "product_version.txt"),
            "build_version": read_fixture(fixture_dir / "build_version.txt"),
            "hardware": read_fixture(fixture_dir / "hardware.json"),
            "network": read_fixture(fixture_dir / "network.json"),
            "filevault": read_fixture(fixture_dir / "filevault_status.txt"),
            "profiles": read_fixture(fixture_dir / "profiles_status.txt"),
        }

    require_macos("inventory collection")
    return {
        "computer_name": run_command(["/usr/sbin/scutil", "--get", "ComputerName"]).stdout,
        "console_user": run_command(["/usr/bin/stat", "-f%Su", "/dev/console"]).stdout,
        "product_version": run_command(["/usr/bin/sw_vers", "-productVersion"]).stdout,
        "build_version": run_command(["/usr/bin/sw_vers", "-buildVersion"]).stdout,
        "hardware": run_command(["/usr/sbin/system_profiler", "SPHardwareDataType", "-json"]).stdout,
        "network": run_command(["/usr/sbin/system_profiler", "SPNetworkDataType", "-json"]).stdout,
        "filevault": run_command(["/usr/bin/fdesetup", "status"]).stdout,
        "profiles": run_command(["/usr/bin/profiles", "status", "-type", "enrollment"]).stdout,
    }


def main() -> int:
    args = parse_args()
    inputs = load_inputs(args.fixture_dir)
    record = build_inventory_record(
        hostname=inputs["computer_name"],
        console_user=inputs["console_user"],
        product_version=inputs["product_version"],
        build_version=inputs["build_version"],
        hardware_payload=inputs["hardware"],
        network_payload=inputs["network"],
        filevault_output=inputs["filevault"],
        profiles_output=inputs["profiles"],
        redact_addresses=not args.include_network_addresses,
    )
    print(json.dumps(inventory_record_to_dict(record), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

