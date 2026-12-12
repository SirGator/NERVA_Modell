import json
from pathlib import Path
import unittest

from gauge import process


class Gauge(unittest.TestCase):
    def test_examples(self):
        for xs, y in json.loads(Path(__file__).with_name("cases.json").read_text()):
            with self.subTest(readings=xs):
                self.assertEqual(process(xs), {"readings": len(xs), "loss": y})
        self.assertEqual(process([]), {"readings": 0, "loss": None})
