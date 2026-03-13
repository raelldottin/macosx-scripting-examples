from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from enterprise_macos_ops.naming import load_existing_names, normalize_prefix, select_next_device_name


class NamingTests(unittest.TestCase):
    def test_normalize_prefix_strips_non_alphanumeric_characters(self) -> None:
        self.assertEqual(normalize_prefix("nyc mac "), "NYC-MAC")

    def test_select_next_device_name_reuses_first_gap(self) -> None:
        existing = {"NY-MAC-0001", "NY-MAC-0003"}
        self.assertEqual(
            select_next_device_name("NY-MAC", existing, width=4, separator="-"),
            "NY-MAC-0002",
        )

    def test_load_existing_names_ignores_blank_lines(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "names.txt"
            path.write_text("NY-MAC-0001\n\nny-mac-0002\n", encoding="utf-8")
            self.assertEqual(load_existing_names(path), {"NY-MAC-0001", "NY-MAC-0002"})


if __name__ == "__main__":
    unittest.main()

