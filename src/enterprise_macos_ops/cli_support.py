from __future__ import annotations

import platform
import subprocess
from pathlib import Path


def require_macos(context: str) -> None:
    if platform.system() != "Darwin":
        raise SystemExit(f"{context} requires macOS or fixture-based execution")


def run_command(command: list[str], *, capture_output: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=True,
        capture_output=capture_output,
        text=True,
    )


def read_fixture(path: str | Path) -> str:
    return Path(path).expanduser().read_text(encoding="utf-8")

