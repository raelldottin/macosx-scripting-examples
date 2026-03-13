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
from enterprise_macos_ops.network import (
    assess_network_quality,
    network_assessment_to_dict,
    network_quality_to_dict,
    parse_network_quality,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture-file", type=Path, help="Use a stored networkQuality JSON fixture.")
    parser.add_argument("--threshold-download", type=float, default=150.0)
    parser.add_argument("--threshold-upload", type=float, default=25.0)
    parser.add_argument("--threshold-latency", type=float, default=75.0)
    parser.add_argument("--threshold-responsiveness", type=float, default=1200.0)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.fixture_file:
        payload = read_fixture(args.fixture_file)
    else:
        require_macos("network diagnostics")
        payload = run_command(["/usr/bin/networkQuality", "-c"]).stdout

    result = parse_network_quality(payload)
    assessment = assess_network_quality(
        result,
        min_download_mbps=args.threshold_download,
        min_upload_mbps=args.threshold_upload,
        max_latency_ms=args.threshold_latency,
        max_responsiveness=args.threshold_responsiveness,
    )
    print(
        json.dumps(
            {
                "result": network_quality_to_dict(result),
                "assessment": network_assessment_to_dict(assessment),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

