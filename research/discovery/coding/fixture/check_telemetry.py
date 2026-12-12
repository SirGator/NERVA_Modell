"""Public examples for the supplied standalone telemetry application."""
import json
from pathlib import Path
import unittest

from telemetry import report


class Telemetry(unittest.TestCase):
    def test_examples(self):
        cases = json.loads(Path(__file__).with_name("examples.json").read_text())
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(report("west", values),
                                 {"sensor": "west", "readings": len(values), "peak": expected})

    def test_empty(self):
        self.assertIsNone(report("east", [])["peak"])
