import csv
import unittest
from collections import Counter
from pathlib import Path

from neural_scaling import runner

from .report import compare

RESULTS = Path(__file__).with_name("results")


class WorkbenchResults(unittest.TestCase):
    def setUp(self):
        self.records = runner.load(RESULTS / "observations.json.gz")["records"]

    def test_paired_report_reproduces_without_private_guest_state(self):
        table = compare(self.records)
        with (RESULTS / "sessions.csv").open() as stream:
            published = list(csv.DictReader(stream))
        self.assertEqual(published, [
            {key: "" if value is None else str(value) for key, value in row.items()}
            for row in table
        ])

    def test_every_visible_function_is_a_native_click_and_reuse_crosses_blocks(self):
        totals = Counter()
        for record in self.records:
            summary = record["summary"]
            arm = summary["arm"]
            cutoff = 3 * record["config"]["block_steps"]
            early, late = set(), set()
            count = 0
            for row in record["journal"]:
                if row["kind"] != "live" or not row["event"].get("used") or row["rgb"] == row["after"]:
                    continue
                self.assertEqual(row["result"]["action"], "click")
                phase = early if row["step"] <= cutoff else late
                phase.add(row["event"]["click"])
                count += 1
            self.assertEqual(set(summary["discovered"]), early)
            self.assertEqual(set(summary["reused"]), early & late)
            self.assertEqual(summary["visible_uses"], count)
            totals[arm] += count
        self.assertEqual(totals, {"joint": 14, "frozen": 10, "random": 21})


if __name__ == "__main__":
    unittest.main()
