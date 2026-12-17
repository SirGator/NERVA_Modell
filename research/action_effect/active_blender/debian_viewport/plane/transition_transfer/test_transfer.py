"""Public archive checks for complete, independent and physically typed transitions."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import capture as c, export, verify


class MirrorTransfer(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = runner.load(c.ARCHIVE)
        cls.first = cls.data["sessions"][0]

    def test_only_scene_changes(self):
        base = runner.load(c.bank.ARCHIVE)
        original = base["guest"]["assets"]
        self.assertNotEqual(original["camera.blend"], c.MIRROR)
        self.assertEqual(self.data["guest"], base["guest"] | {"assets": original | {"camera.blend": c.MIRROR}})
        self.assertEqual(self.data["orders"], base["orders"])
        with self.assertRaises(ValueError):
            verify.check_inputs(self.data | {"guest": base["guest"]})

    def test_all_physical_steps(self):
        for session in self.data["sessions"]:
            first = export.original.audit(session)
            self.assertEqual(set(first), set(c.bank.POSES))
            self.assertEqual(len(session["rows"]), 100)
            self.assertEqual(len(session["waits"]), 25)
            self.assertEqual(sum(r["before_pose"] == r["after_pose"] for r in session["rows"]), 20)
        with self.assertRaises(ValueError):
            export.original.audit(self.first | {"waits": self.first["waits"][1:]})

    def test_untyped_hardware(self):
        for kind, field, value in (("rows", "event", None), ("rows", "reports", [["left"]]),
                                   ("waits", "reports", [["up"], []]), ("waits", "after_pose", [1, 0])):
            broken = deepcopy(self.first)
            broken[kind][0][field] = value
            with self.assertRaises(ValueError):
                export.original.audit(broken)

    def test_reject_duplicate_and_unobserved_packets(self):
        with self.assertRaises(ValueError):
            verify.check_inputs(self.data | {"phasic": self.data["phasic"] * 2})
        for name, count in verify.bank.FIELDS.items():
            table = dict(self.data[name])
            table[next(iter(table))] = [[1000, 6 * count]]
            with self.assertRaises(ValueError):
                verify.check_inputs(self.data | {name: table})

    def test_variation_in_timing_cannot_be_merged(self):
        codes = {"a": [[100, 4], [500, 7]], "b": [[101, 4], [500, 7]]}
        self.assertEqual(verify.bank.coding(codes, codes), {"timed": 2, "support": 1})
        self.assertEqual(len(verify.representations({"coarse": codes}, set(codes), "coarse")), 2)

    def test_position_grouping_includes_revisits(self):
        tables, summary = verify.evaluate(self.data)
        self.assertEqual(len(tables["steps.csv"]), 250)
        self.assertEqual(len(tables["comparisons.csv"]), 125)
        self.assertEqual(len(tables["poses.csv"]), 75)
        for group in summary["stable_per_order"]:
            records = [r for r in tables["poses.csv"] if r["order"] == group]
            self.assertEqual(len(records), 25)
            self.assertEqual(sum(r["coarse_in_horizontal"] is not None for r in records), 5)
            self.assertEqual(sum(r["coarse_timed"] == 1 for r in records),
                             summary["stable_per_order"][group]["coarse_timed"])

    def test_address_aliases_keep_multiplicity_and_first_times_separate(self):
        from . import collision

        codes = {(1, 0): [[100, 4], [300, 4], [500, 7]], (2, 0): [[100, 4], [501, 7]],
                 (0, 0): [[100, 4], [500, 8]]}
        rows = list(collision.compare(codes))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["first_excess"], {4: 1})
        self.assertEqual(rows[0]["changed_arrivals"], 1)
        self.assertEqual(rows[0]["range_us"], [1, 1])
