"""Small safety checks without guest, model allocation or large files."""
from pathlib import Path
import unittest
from unittest.mock import patch

from .hundred import GIB, SIZES, budget, plan


class Limits(unittest.TestCase):
    dims = {"cell": 44, "pending": 2}

    def test_matched(self):
        self.assertEqual(len(plan()), 14)
        for n in SIZES:
            self.assertEqual([side for size, side in plan() if size == n], ["a", "d"])

    @patch("shutil.disk_usage")
    @patch.object(Path, "read_text")
    def test_guards(self, read, disk):
        read.return_value = "MemAvailable: 31457280 kB"
        disk.return_value.free = 20*GIB
        args = (Path(), SIZES[-1], self.dims, 0)
        self.assertEqual(budget(*args)["raw_bytes"], 4_600_000_000)
        with self.assertRaises(ValueError):
            budget(Path(), 100_000_001, self.dims, 0)
        with self.assertRaises(MemoryError):
            budget(*args[:3], 7*GIB)
        disk.return_value.free = 10*GIB
        with self.assertRaises(OSError):
            budget(*args)
        read.return_value = "MemAvailable: 10485760 kB"
        with self.assertRaises(MemoryError):
            budget(*args)
