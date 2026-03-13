from __future__ import annotations

import unittest

from enterprise_macos_ops.network import assess_network_quality, parse_network_quality


NETWORK_QUALITY_PAYLOAD = """
{
  "interface_name": "en0",
  "os_version": "Version 15.7.4 (Build 24G517)",
  "base_rtt": 22.78,
  "dl_throughput": 845000000,
  "ul_throughput": 51000000,
  "responsiveness": 801.0,
  "test_endpoint": "us-east-1.example.net",
  "start_date": "2026-03-13 08:03:09.722",
  "end_date": "2026-03-13 08:03:27.788"
}
"""


class NetworkTests(unittest.TestCase):
    def test_parse_network_quality_converts_throughput_to_mbps(self) -> None:
        result = parse_network_quality(NETWORK_QUALITY_PAYLOAD)
        self.assertEqual(result.download_mbps, 845.0)
        self.assertEqual(result.upload_mbps, 51.0)

    def test_assess_network_quality_flags_failing_thresholds(self) -> None:
        result = parse_network_quality(NETWORK_QUALITY_PAYLOAD)
        assessment = assess_network_quality(
            result,
            min_download_mbps=900.0,
            min_upload_mbps=60.0,
            max_latency_ms=10.0,
            max_responsiveness=700.0,
        )
        self.assertEqual(assessment.status, "warn")
        self.assertEqual(len(assessment.findings), 4)


if __name__ == "__main__":
    unittest.main()

