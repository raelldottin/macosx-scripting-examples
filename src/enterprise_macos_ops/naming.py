from __future__ import annotations

import re
from pathlib import Path


def normalize_prefix(prefix: str) -> str:
    normalized = re.sub(r"[^A-Za-z0-9]+", "-", prefix.strip().upper()).strip("-")
    if not normalized:
        raise ValueError("prefix must contain at least one alphanumeric character")
    return normalized


def load_existing_names(path: str | Path | None) -> set[str]:
    if path is None:
        return set()
    names = set()
    for raw_line in Path(path).expanduser().read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip().upper()
        if stripped:
            names.add(stripped)
    return names


def select_next_device_name(
    prefix: str,
    existing_names: set[str],
    *,
    width: int = 4,
    separator: str = "-",
    start: int = 1,
) -> str:
    normalized_prefix = normalize_prefix(prefix)
    pattern = re.compile(
        rf"^{re.escape(normalized_prefix)}{re.escape(separator)}(\d{{{width}}})$"
    )
    allocated = {
        int(match.group(1))
        for name in existing_names
        if (match := pattern.match(name))
    }
    candidate = start
    while candidate in allocated:
        candidate += 1
    return f"{normalized_prefix}{separator}{candidate:0{width}d}"

