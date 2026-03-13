# User Guide

## Overview

These examples target common macOS technology operations workflows:

- endpoint inventory and compliance evidence
- network triage and service desk diagnostics
- device naming during provisioning
- controlled application deployment and removal
- upgrade readiness planning

All scripts emit JSON so the output can be stored in ticket notes, evidence folders, or downstream automation.

## Prerequisites

- macOS with Python 3.11 or later
- operator permissions appropriate to the workflow being run
- a clean staging location for DMG deployment tests
- no secrets stored in shell history or source files

Install the package locally:

```bash
make venv
source .venv/bin/activate
```

## Script reference

### `collect_endpoint_inventory.py`

Collects a redacted endpoint inventory record.

```bash
python3 scripts/collect_endpoint_inventory.py
python3 scripts/collect_endpoint_inventory.py --include-network-addresses
python3 scripts/collect_endpoint_inventory.py --fixture-dir tests/fixtures/inventory
```

### `collect_network_diagnostics.py`

Runs `networkQuality -c` and evaluates the results against thresholds.

```bash
python3 scripts/collect_network_diagnostics.py
python3 scripts/collect_network_diagnostics.py \
  --threshold-download 200 \
  --threshold-upload 50 \
  --threshold-latency 50 \
  --threshold-responsiveness 900
```

### `assign_device_name.py`

Allocates the next compliant device name from a newline-delimited export.

```bash
python3 scripts/assign_device_name.py \
  --prefix NY-MAC \
  --existing-names-file tests/fixtures/device_names.txt
python3 scripts/assign_device_name.py \
  --prefix NY-MAC \
  --existing-names-file tests/fixtures/device_names.txt \
  --apply
```

### `deploy_dmg_application.py`

Installs an application from a validated DMG.

```bash
python3 scripts/deploy_dmg_application.py \
  --source-dmg /path/to/package.dmg \
  --app-name Example.app \
  --expected-sha256 <sha256> \
  --install-path /Applications \
  --dry-run
```

Optional controls:

- `--download-url` for HTTPS downloads
- `--expected-team-id` to enforce code-signing provenance
- `--keep-download` to retain a downloaded DMG for later inspection

### `remove_managed_application.py`

Stops known processes, removes the app bundle, and optionally removes support files.

```bash
python3 scripts/remove_managed_application.py \
  --app-path /Applications/Example.app \
  --process-name Example \
  --support-path ~/Library/Application\\ Support/Example \
  --dry-run
```

### `plan_macos_upgrade.py`

Performs a readiness check and builds a `startosinstall` command.

```bash
python3 scripts/plan_macos_upgrade.py \
  --target-version 15.7.4 \
  --installer-path "/Applications/Install macOS Sequoia.app"
python3 scripts/plan_macos_upgrade.py \
  --target-version 15.7.4 \
  --installer-path "/Applications/Install macOS Sequoia.app" \
  --execute
```

## Troubleshooting

- If inventory collection fails on a non-macOS host, use fixtures instead of live execution.
- If a DMG install fails, confirm the checksum, mountability, and expected app name before re-running.
- If a device naming run proposes an unexpected value, inspect the source inventory export for formatting drift or duplicate records.
- If an upgrade plan is blocked, review free space, AC power, and installer path readiness.
