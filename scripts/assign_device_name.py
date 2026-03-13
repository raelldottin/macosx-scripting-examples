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

from enterprise_macos_ops.cli_support import require_macos, run_command
from enterprise_macos_ops.naming import load_existing_names, normalize_prefix, select_next_device_name


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True, help="Approved device naming prefix, for example NY-MAC.")
    parser.add_argument("--existing-names-file", type=Path, help="Newline-delimited inventory export.")
    parser.add_argument("--width", type=int, default=4)
    parser.add_argument("--separator", default="-")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply the name locally with scutil. Without this flag the script stays in plan mode.",
    )
    return parser.parse_args()


def apply_name(device_name: str) -> None:
    require_macos("device naming")
    for flag in ("ComputerName", "LocalHostName", "HostName"):
        run_command(["/usr/sbin/scutil", "--set", flag, device_name], capture_output=False)


def main() -> int:
    args = parse_args()
    existing_names = load_existing_names(args.existing_names_file)
    candidate = select_next_device_name(
        args.prefix,
        existing_names,
        width=args.width,
        separator=args.separator,
    )

    if args.apply:
        apply_name(candidate)

    print(
        json.dumps(
            {
                "prefix": normalize_prefix(args.prefix),
                "candidate_name": candidate,
                "existing_name_count": len(existing_names),
                "applied": args.apply,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

