from __future__ import annotations

import unittest

from enterprise_macos_ops.inventory import (
    build_inventory_record,
    parse_filevault_status,
    parse_mdm_enrollment,
)


HARDWARE_PAYLOAD = """
{
  "SPHardwareDataType": [
    {
      "machine_name": "MacBook Pro",
      "machine_model": "Mac15,12",
      "chip_type": "Apple M4 Pro",
      "serial_number": "C02TEST12345"
    }
  ]
}
"""

NETWORK_PAYLOAD = """
{
  "SPNetworkDataType": [
    {
      "_name": "Wi-Fi",
      "hardware": "AirPort",
      "interface": "en0",
      "IPv4": {
        "Addresses": ["10.42.18.55"]
      },
      "Ethernet": {
        "MAC Address": "aa:bb:cc:dd:ee:ff"
      },
      "spnetwork_service_order": 0,
      "type": "AirPort"
    }
  ]
}
"""


class InventoryTests(unittest.TestCase):
    def test_parse_filevault_status_normalizes_output(self) -> None:
        self.assertEqual(parse_filevault_status("FileVault is On.\n"), "on")
        self.assertEqual(parse_filevault_status("FileVault is Off.\n"), "off")

    def test_parse_mdm_enrollment_reads_profiles_output(self) -> None:
        enrolled, status = parse_mdm_enrollment("Enrolled via DEP: Yes\nMDM enrollment: Yes\n")
        self.assertTrue(enrolled)
        self.assertIn("MDM enrollment: Yes", status)

    def test_build_inventory_record_redacts_ipv4_addresses(self) -> None:
        record = build_inventory_record(
            hostname="NYC-MAC-0001",
            console_user="jsmith",
            product_version="15.7.4",
            build_version="24G517",
            hardware_payload=HARDWARE_PAYLOAD,
            network_payload=NETWORK_PAYLOAD,
            filevault_output="FileVault is On.\n",
            profiles_output="Enrolled via DEP: Yes\nMDM enrollment: Yes\n",
            redact_addresses=True,
        )
        self.assertEqual(record.serial_number, "C02TEST12345")
        self.assertTrue(record.mdm_enrolled)
        self.assertEqual(record.network_interfaces[0].ipv4_addresses, ("10.42.18.x",))


if __name__ == "__main__":
    unittest.main()

