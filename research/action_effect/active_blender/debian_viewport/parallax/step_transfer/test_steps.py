"""Public verification of the full two-step magnitude panel."""

from copy import deepcopy
from itertools import product
from unittest import TestCase

from neural_scaling import runner

from . import capture as c, export, verify


class TwoSteps(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = runner.load(c.ARCHIVE)
        cls.tables, cls.stats = verify.evaluate(cls.data)

    def test_device_contract(self):
        self.assertEqual(list(map(c.DELTA.get, c.PORTS)), [2, -3, -2, 3])
        self.assertEqual(c.endpoint(-6, "left"), -6)
        self.assertEqual(c.endpoint(6, "up"), 6)
        self.assertEqual(c.endpoint(-3, "up"), 0)
        self.assertEqual(c.endpoint(2, "left"), 0)
        with self.assertRaises(ValueError):
            c.endpoint(0, "other")
        self.assertEqual(sum(a != b for a, b in zip(c.operator().splitlines(),
                             c.base.operator("translation").splitlines(), strict=True)), 3)

    def test_all_physical_contexts(self):
        for family, scene in c.CASES:
            triples = [t for t in self.data["triples"] if (t["family"], t["scene"]) == (family, scene)]
            self.assertEqual(len(triples), 16)
            cases = {(t["kind"], t["direction"], abs(c.DELTA[t["key1"]]), abs(c.DELTA[t["key2"]]))
                     for t in triples}
            self.assertEqual(cases, set(product(("inner", "outer"), ("right", "left"), (2, 3), (2, 3))))
            rows = [r for r in self.tables["steps.csv"] if (r["family"], r["scene"]) == (family, scene)]
            self.assertEqual([sum(r["kind"] == k for r in rows) for k in ("move", "bound", "wait")],
                             [48, 4, 8])
            self.assertTrue(all(r["actual"] in (0, r["requested"]) for r in rows))

    def test_reject_reordered_or_missing_action_receipts(self):
        for step, field, changed in ((1, "reports", [["right"], []]), (3, "reports", [["right"]]),
                                     (4, "before", "other"), (5, "event", None), (6, "after_pose", 6),
                                     (7, "elapsed_us", 10)):
            sessions = deepcopy(self.data["sessions"])
            sessions[0]["rows"][step - 1][field] = changed
            with self.assertRaises(ValueError):
                export.receipts(sessions)
        sessions = deepcopy(self.data["sessions"])
        sessions[-1]["readonly"][0] = False
        with self.assertRaises(ValueError):
            export.receipts(sessions)

    def test_reject_edited_second_port(self):
        changed = deepcopy(self.data["triples"])
        changed[0]["port2"] = (changed[0]["port2"] + 1) % 4
        with self.assertRaises(ValueError):
            verify.validate(self.data | {"triples": changed})

    def test_missing_phasic_or_excess_tonic(self):
        with self.assertRaises(ValueError):
            verify.validate(self.data | {"phasic": self.data["phasic"][1:]})
        for name, count in verify.FIELDS.items():
            table = dict(self.data[name])
            table[next(iter(table))] = [[1000, 6 * count]]
            with self.assertRaises(ValueError):
                verify.validate(self.data | {name: table})

    def test_same_support_does_not_replace_exact_timing(self):
        t = self.data["triples"][0]
        events = list(self.data["stimuli"][t["a"]])
        events[0] = [events[0][0]+1, events[0][1]]
        altered = self.data | {"stimuli": self.data["stimuli"] | {"test": events},
                               "coarse": self.data["coarse"] | {"test": self.data["coarse"][t["a"]]}}
        effects = {tuple(e["pair"]): e for e in self.data["phasic"]}
        effects["test", t["b"]] = effects[t["a"], t["b"]]
        result = verify.compare(altered, effects, t, t | {"a": "test"})
        self.assertEqual(result["a_stimuli_support"], 1)
        self.assertEqual(result["a_stimuli"], 0)

    def test_paired_contrasts(self):
        self.assertEqual(len(self.tables["matched.csv"]), 32)
        self.assertEqual(len(self.tables["swaps.csv"]), 32)
        for row in self.tables["matched.csv"]:
            self.assertNotEqual(row["short_port2"], row["long_port2"])
            self.assertEqual(abs(c.DELTA[c.PORTS[row["short_port2"]]]), 2)
            self.assertEqual(abs(c.DELTA[c.PORTS[row["long_port2"]]]), 3)

    def test_digest_integrity_and_same_endpoint_controls(self):
        from . import prefix_audit

        self.assertEqual(len(prefix_audit.audit(self.data)), 64)
        self.assertEqual(self.stats["matches"]["ab_tonic"], 32)
        self.assertEqual(self.stats["matches"]["ab_rgb"], 27)
        self.assertTrue(all(v for k, v in self.stats.items() if k.endswith("_gate")))

    def test_stable_revisits_including_pixels_that_drifted(self):
        for session in self.data["sessions"]:
            for name in verify.FIELDS:
                for row in session["rows"]:
                    ref = session["camera_positions"][str(row["after_pose"])]
                    self.assertEqual(self.data[name][row["after"]], self.data[name][ref])
