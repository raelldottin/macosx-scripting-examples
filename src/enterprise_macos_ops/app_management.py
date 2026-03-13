from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class RemovalPlan:
    app_path: Path
    process_names: tuple[str, ...]
    support_paths: tuple[Path, ...]
    dry_run: bool
    preserve_user_data: bool


def build_removal_plan(
    app_path: str | Path,
    process_names: list[str] | tuple[str, ...],
    support_paths: list[str | Path] | tuple[str | Path, ...],
    *,
    dry_run: bool,
    preserve_user_data: bool,
) -> RemovalPlan:
    normalized_processes = tuple(sorted({name.strip() for name in process_names if name.strip()}))
    normalized_support_paths = tuple(
        Path(path).expanduser()
        for path in support_paths
        if str(path).strip()
    )
    return RemovalPlan(
        app_path=Path(app_path).expanduser(),
        process_names=normalized_processes,
        support_paths=normalized_support_paths,
        dry_run=dry_run,
        preserve_user_data=preserve_user_data,
    )

