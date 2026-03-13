from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class NetworkQualityResult:
    interface_name: str
    os_version: str
    base_rtt_ms: float
    download_mbps: float
    upload_mbps: float
    responsiveness: float
    test_endpoint: str
    start_date: str
    end_date: str


@dataclass(frozen=True, slots=True)
class NetworkAssessment:
    status: str
    findings: tuple[str, ...]
    thresholds: dict[str, float]


def _load_json(payload: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return json.loads(payload)


def parse_network_quality(payload: str | dict[str, Any]) -> NetworkQualityResult:
    data = _load_json(payload)
    return NetworkQualityResult(
        interface_name=data["interface_name"],
        os_version=data["os_version"],
        base_rtt_ms=round(float(data["base_rtt"]), 2),
        download_mbps=round(float(data["dl_throughput"]) / 1_000_000, 2),
        upload_mbps=round(float(data["ul_throughput"]) / 1_000_000, 2),
        responsiveness=round(float(data["responsiveness"]), 2),
        test_endpoint=data["test_endpoint"],
        start_date=data["start_date"],
        end_date=data["end_date"],
    )


def assess_network_quality(
    result: NetworkQualityResult,
    *,
    min_download_mbps: float,
    min_upload_mbps: float,
    max_latency_ms: float,
    max_responsiveness: float,
) -> NetworkAssessment:
    findings = []
    if result.download_mbps < min_download_mbps:
        findings.append(
            f"download throughput {result.download_mbps} Mbps is below {min_download_mbps} Mbps"
        )
    if result.upload_mbps < min_upload_mbps:
        findings.append(
            f"upload throughput {result.upload_mbps} Mbps is below {min_upload_mbps} Mbps"
        )
    if result.base_rtt_ms > max_latency_ms:
        findings.append(
            f"base latency {result.base_rtt_ms} ms exceeds {max_latency_ms} ms"
        )
    if result.responsiveness > max_responsiveness:
        findings.append(
            f"responsiveness {result.responsiveness} exceeds {max_responsiveness}"
        )
    status = "pass" if not findings else "warn"
    return NetworkAssessment(
        status=status,
        findings=tuple(findings),
        thresholds={
            "min_download_mbps": min_download_mbps,
            "min_upload_mbps": min_upload_mbps,
            "max_latency_ms": max_latency_ms,
            "max_responsiveness": max_responsiveness,
        },
    )


def network_quality_to_dict(result: NetworkQualityResult) -> dict[str, Any]:
    return asdict(result)


def network_assessment_to_dict(assessment: NetworkAssessment) -> dict[str, Any]:
    return asdict(assessment)

