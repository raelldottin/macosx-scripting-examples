from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class NetworkInterface:
    service_name: str
    interface: str
    hardware: str
    interface_type: str
    ipv4_addresses: tuple[str, ...]
    mac_address: str | None
    primary: bool


@dataclass(frozen=True, slots=True)
class InventoryRecord:
    hostname: str
    serial_number: str
    model_name: str
    model_identifier: str
    chip_type: str | None
    os_version: str
    build_version: str
    console_user: str
    filevault_state: str
    mdm_enrolled: bool
    mdm_status: str
    network_interfaces: tuple[NetworkInterface, ...]
    generated_at: str


def _load_json(payload: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return json.loads(payload)


def parse_hardware_overview(payload: str | dict[str, Any]) -> dict[str, str | None]:
    data = _load_json(payload)
    overview = data["SPHardwareDataType"][0]
    return {
        "serial_number": overview.get("serial_number"),
        "model_name": overview.get("machine_name"),
        "model_identifier": overview.get("machine_model"),
        "chip_type": overview.get("chip_type"),
    }


def redact_ipv4(address: str) -> str:
    parts = address.split(".")
    if len(parts) != 4:
        return address
    return ".".join(parts[:3] + ["x"])


def parse_network_overview(
    payload: str | dict[str, Any],
    *,
    redact_addresses: bool,
) -> tuple[NetworkInterface, ...]:
    data = _load_json(payload)
    interfaces = []
    for entry in data.get("SPNetworkDataType", []):
        ipv4 = tuple(entry.get("IPv4", {}).get("Addresses", entry.get("ip_address", [])))
        if redact_addresses:
            ipv4 = tuple(redact_ipv4(address) for address in ipv4)
        interface = NetworkInterface(
            service_name=entry.get("_name", "unknown"),
            interface=entry.get("interface", "unknown"),
            hardware=entry.get("hardware", "unknown"),
            interface_type=entry.get("type", "unknown"),
            ipv4_addresses=ipv4,
            mac_address=entry.get("Ethernet", {}).get("MAC Address"),
            primary=entry.get("spnetwork_service_order") == 0,
        )
        interfaces.append(interface)
    return tuple(interfaces)


def parse_filevault_status(output: str) -> str:
    normalized = output.strip().lower()
    if "filevault is on" in normalized:
        return "on"
    if "filevault is off" in normalized:
        return "off"
    if "deferred" in normalized:
        return "deferred"
    return normalized


def parse_mdm_enrollment(output: str) -> tuple[bool, str]:
    normalized_lines = [line.strip() for line in output.splitlines() if line.strip()]
    status = " | ".join(normalized_lines)
    enrolled = any(line.endswith("Yes") for line in normalized_lines if line.startswith("MDM enrollment"))
    return enrolled, status


def build_inventory_record(
    *,
    hostname: str,
    console_user: str,
    product_version: str,
    build_version: str,
    hardware_payload: str | dict[str, Any],
    network_payload: str | dict[str, Any],
    filevault_output: str,
    profiles_output: str,
    redact_addresses: bool,
    generated_at: datetime | None = None,
) -> InventoryRecord:
    hardware = parse_hardware_overview(hardware_payload)
    mdm_enrolled, mdm_status = parse_mdm_enrollment(profiles_output)
    timestamp = generated_at or datetime.now(UTC)
    return InventoryRecord(
        hostname=hostname.strip(),
        serial_number=hardware["serial_number"] or "unknown",
        model_name=hardware["model_name"] or "unknown",
        model_identifier=hardware["model_identifier"] or "unknown",
        chip_type=hardware["chip_type"],
        os_version=product_version.strip(),
        build_version=build_version.strip(),
        console_user=console_user.strip(),
        filevault_state=parse_filevault_status(filevault_output),
        mdm_enrolled=mdm_enrolled,
        mdm_status=mdm_status,
        network_interfaces=parse_network_overview(
            network_payload,
            redact_addresses=redact_addresses,
        ),
        generated_at=timestamp.isoformat(),
    )


def inventory_record_to_dict(record: InventoryRecord) -> dict[str, Any]:
    return asdict(record)

