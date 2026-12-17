"""Reproducible checks of the held-out crossings, controls and observed frames."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import capture as c, export, verify


class CrossingTransfer(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = runner.load(c.ARCHIVE)
        cls.tables, cls.stats = verify.evaluate(cls.data)

    def test_exact_exposures_and_controls(self):
        for scene in c.base.SCENES:
            rows = [r for r in self.tables["steps.csv"] if r["scene"] == scene]
            self.assertEqual([sum(r["kind"] == k for r in rows) for k in ("move", "bound", "wait")],
                             [12, 2, 5])
            self.assertTrue(all(r["phasic_ok"] and r["optical"] for r in rows))

    def test_both_roles_change(self):
        self.assertEqual(len(self.data["triples"]), 8)
        self.assertEqual(len(self.tables["roles.csv"]), 12)
        for row in self.tables["roles.csv"]:
            expected = int(row["role"] == ("b" if row["kind"] == "inner" else "a"))
            for key in ("coarse", "stimuli", "coarse_support", "stimuli_support"):
                self.assertEqual(row[key], expected)
        self.assertEqual(self.stats["equal_rgb_on_shared_role"], 2)

    def test_no_training_alias(self):
        self.assertTrue(self.stats["disjoint_gate"])
        self.assertFalse(any(self.stats["overlap"].values()))
        self.assertTrue(all(self.stats[k] for k in ("tonic_gate", "central_gate", "optical_gate", "phasic_gate")))

    def test_reject_incomplete_guest_receipts(self):
        for step, field, changed in ((1, "reports", [["right"], []]), (7, "reports", [["right"]]),
                                     (8, "before", "other"), (13, "event", None), (14, "after_pose", 1)):
            sessions = deepcopy(self.data["sessions"])
            sessions[0]["rows"][step - 1][field] = changed
            with self.assertRaises(ValueError):
                export.triples(sessions)
        sessions = deepcopy(self.data["sessions"])
        sessions[-1]["readonly"][0] = False
        with self.assertRaises(ValueError):
            export.triples(sessions)

    def test_reject_triplet_splice(self):
        observed = deepcopy(self.data["triples"])
        observed[1]["c"] = observed[-1]["c"]
        with self.assertRaises(ValueError):
            verify.validate(self.data | {"triples": observed})

    def test_reject_duplicate_and_unobserved_packets(self):
        with self.assertRaises(ValueError):
            verify.validate(self.data | {"phasic": self.data["phasic"] * 2})
        for name, count in verify.FIELDS.items():
            table = dict(self.data[name])
            table[next(iter(table))] = [[1000, 6 * count]]
            with self.assertRaises(ValueError):
                verify.validate(self.data | {name: table})

    def test_same_address_support_is_not_the_same_time_code(self):
        a, b = [[1, 142], [400, 143]], [[11, 142], [410, 143]]
        for k in verify.FIELDS:
            metrics = verify.overlap({"panels": {"p": {}}, "stimuli": {"p": a}, "coarse": {"p": a}},
                                     {"panels": {"q": {}}, "stimuli": {"q": b}, "coarse": {"q": b}})
            self.assertEqual(metrics[k + "_support"], 1)
            self.assertEqual(metrics[k + "_timed"], 0)
