"""Reject preflight leakage, unobserved splices, changed chronology and false winners."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import analysis, credit_audit, study


class ReplayTest(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables, cls.samples, cls.trained = study.inputs()
        cls.forward = cls.tables["forward"]

    def test_published_physical_scope(self):
        self.assertEqual(len(self.trained), 8)
        self.assertEqual(len(self.samples), 8)
        for sample in self.samples:
            self.assertEqual(set(sample), {"op", "motor", "tonic", "pulses"})
        other = self.tables["reverse"]
        self.assertEqual(len(self.forward.edges), 125)
        changed = []
        for location, (_, start, target, end, pulses) in self.forward.edges.items():
            _, a, b, d, effect = other.edges[location]
            self.assertEqual(target, b)
            self.assertEqual(self.forward.coarse[start], other.coarse[a])
            self.assertEqual(self.forward.coarse[end], other.coarse[d])
            if effect != pulses:
                changed.append(location)
        self.assertEqual(changed, [((-1, 0), "left")])

    def test_only_confirmed_port_receives_first_credit(self):
        old = {"recency": {"weight": [0.] * 4}}
        credit = {"copy": [[46000, 1]], "motor": 1, "sensory": [[49500, 12]],
                  "recency": {"changes": [0, 115, 0, 0], "weight": [0., 0.207, 0., 0.]}}
        study.check_credit("intact", old, credit)
        bad = credit | {"recency": {"changes": [115] * 4, "weight": [0.207] * 4}}
        for case in (bad, credit | {"sensory": []}, credit | {"copy": []}):
            with self.assertRaises(ValueError):
                study.check_credit("intact", old, case)

    def test_growth_without_current_confirmation(self):
        start = {"recency": {"weight": [0.20, 0., 0., 0.]}}
        no_copy = {"motor": "wait", "copy": [], "sensory": [],
                   "recency": {"changes": [100, 0, 0, 0], "weight": [0.184, 0., 0., 0.]}}
        study.check_credit("intact", start, no_copy)
        no_copy["recency"]["weight"][1] = 0.0018
        with self.assertRaises(ValueError):
            study.check_credit("intact", start, no_copy)

    def test_break_in_physical_history(self):
        lap = study.run(None, self.forward, self.samples, 95801, "uniform")
        lap["rows"][5]["source_step"] = 0
        with self.assertRaises(ValueError):
            analysis.trace(lap, self.forward, self.samples, self.trained)

    def test_exact_early_tie_threshold(self):
        for gap in (0, 49, 50):
            packet = {"quorum_us": [19001, 19001 + gap, None, None], "prepared_us": [15001, 15081, 15161, 15241],
                      "action": "wait" if gap < 50 else 0}
            self.assertEqual(analysis.competition(packet)["near"], int(gap < 50))
        silent = analysis.competition({"quorum_us": [None] * 4, "action": "wait"})
        self.assertEqual((silent["silent"], silent["near"]), (1, 0))

    def test_paired_interval(self):
        self.assertEqual(analysis.paired_interval([3] * 6), (3., 3.))
        x, y = analysis.paired_interval([-1, 1, 0, -2, 0, 2])
        self.assertEqual(x, -y)

    def test_fork_must_preserve_forecast(self):
        lap = runner.load(study.ARCHIVE)["sessions"][0]
        row = deepcopy(lap["rows"][1])
        self.assertEqual(len(row["probes"]), 2)
        study.fork_integrity(row["probes"], row["proposal"])
        row["probes"][1]["forecast"] = None
        with self.assertRaises(ValueError):
            study.fork_integrity(row["probes"], row["proposal"])

    def test_credit_counter_witness(self):
        lap = runner.load(study.ARCHIVE)["sessions"][0]
        credit_audit.check(lap, self.forward)
        lap["rows"][0]["receipt"]["recency"]["changes"][0] += 1
        with self.assertRaises(ValueError):
            credit_audit.check(lap, self.forward)
