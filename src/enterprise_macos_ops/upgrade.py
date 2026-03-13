from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class PowerState:
    power_source: str
    battery_percent: int | None
    charging: bool | None


@dataclass(frozen=True, slots=True)
class UpgradePlan:
    ready: bool
    blockers: tuple[str, ...]
    checks: tuple[str, ...]
    command: tuple[str, ...]


def parse_power_state(output: str) -> PowerState:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    power_source = "unknown"
    battery_percent = None
    charging = None
    if lines:
        source_match = re.search(r"Now drawing from '([^']+)'", lines[0])
        if source_match:
            power_source = source_match.group(1)
    if len(lines) > 1:
        battery_match = re.search(r"(\d+)%", lines[1])
        if battery_match:
            battery_percent = int(battery_match.group(1))
        charging = "charging" in lines[1].lower()
    return PowerState(
        power_source=power_source,
        battery_percent=battery_percent,
        charging=charging,
    )


def build_startosinstall_command(
    installer_path: str | Path,
    *,
    erase_install: bool,
) -> tuple[str, ...]:
    binary = Path(installer_path) / "Contents" / "Resources" / "startosinstall"
    command = [str(binary), "--agreetolicense", "--forcequitapps"]
    if erase_install:
        command.append("--eraseinstall")
    return tuple(command)


def evaluate_upgrade_readiness(
    *,
    free_space_gb: float,
    minimum_free_space_gb: float,
    power_state: PowerState,
    minimum_battery_percent: int,
    installer_path: str | Path,
    erase_install: bool,
) -> UpgradePlan:
    checks = []
    blockers = []
    installer = Path(installer_path)
    startosinstall = installer / "Contents" / "Resources" / "startosinstall"

    if startosinstall.exists():
        checks.append(f"installer present at {startosinstall}")
    else:
        blockers.append(f"missing startosinstall at {startosinstall}")

    if free_space_gb >= minimum_free_space_gb:
        checks.append(
            f"free space {free_space_gb:.1f} GB meets minimum {minimum_free_space_gb:.1f} GB"
        )
    else:
        blockers.append(
            f"free space {free_space_gb:.1f} GB is below minimum {minimum_free_space_gb:.1f} GB"
        )

    if power_state.power_source == "AC Power":
        checks.append("device is on AC power")
    elif power_state.battery_percent is not None and power_state.battery_percent >= minimum_battery_percent:
        checks.append(
            f"battery level {power_state.battery_percent}% meets minimum {minimum_battery_percent}%"
        )
    else:
        blockers.append("device must be on AC power or above the minimum battery threshold")

    return UpgradePlan(
        ready=not blockers,
        blockers=tuple(blockers),
        checks=tuple(checks),
        command=build_startosinstall_command(installer_path, erase_install=erase_install),
    )
