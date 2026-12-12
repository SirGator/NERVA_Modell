"""Small synthetic fixtures for the E6 archive evaluator. No guest or model needed."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from observatory import journal
from .context_report import (CORE, COSTS, FROZEN, PHASES, PLAN, PRACTICE, SERIES, WIRING, compare_block,
                             differences, errors, grid, hypothesis, inspect, read_trace, scores, summarize)
from .context_scale import schedule, summarize as original
from .run import KEYS


def targets():
    return [step[3] for step in schedule(7611) if step[0] == "shift"]


def blocks(s):
    return {phase: deepcopy(s) for phase in PHASES}


class ContextReportTests(TestCase):
    def setUp(self):
        goals = targets()
        perfect = scores(goals, goals)
        blind = scores(goals, [None]*48)
        self.runs = {}
        for tau, width, wiring in PLAN:
            self.runs[tau, width, wiring] = dict(
                tau=tau, width=width, seed=wiring, live=False, edges=100+width, context_edges=width,
                scores=blocks(perfect if width else blind), blocked=blocks(blind), unscaled=blocks(blind),
                retained=dict(trials=52, correct=50, changed=2), **dict.fromkeys(COSTS, 2))

    def test_scoring_and_all_three_fourth_action_errors(self):
        g = targets()
        r = g.copy()
        r[3] = g[2]
        r[9] = next(g[i+2] for i in range(0, 48, 6) if g[i+1] == g[7] and i != 6)
        r[15] = None
        r[18] = None
        r[21] = g[20]  # Third key is right but the first key is wrong.
        r[29] = KEYS[0]  # Late extra key breaks quiet, not prefix4.
        result = scores(g, r)
        self.assertEqual(result, original(g, r))
        self.assertEqual(errors(result), dict(repeat=1, other_branch=1, other=1))
        self.assertEqual((result["forks"], result["prefix4"], result["prefix6"], result["quiet"]),
                         (3, 4, 3, 7))

    def test_prespecified_thresholds_and_control_ties(self):
        g = targets()
        r = g.copy()
        r[2] = r[9] = None
        response = scores(g, r)
        blocked = scores(g, [None]*48)
        self.assertTrue(compare_block(response, blocked, blocked)["combination"])
        self.assertFalse(compare_block(response, blocked, response)["context"])
        self.assertFalse(compare_block(response, response, blocked)["context"])
        r[17] = KEYS[0]
        self.assertFalse(compare_block(scores(g, r), blocked, blocked)["combination"])

    def test_large_control_deviation_is_reported_for_matching_tau_only(self):
        run = self.runs[50, 16384, 92]
        run["blocked"]["zoom"] = deepcopy(run["scores"]["zoom"])
        mismatch, = differences(7611, self.runs)
        self.assertEqual((mismatch["tau"], mismatch["width"], mismatch["wiring"], mismatch["phase"]),
                         (50, 16384, 92, "zoom"))
        self.assertEqual(len(mismatch["blocked_vs_zero"]), 8)

    def test_separate_width_denominators_and_retention(self):
        result = summarize({7611:self.runs, 7613:self.runs}, "scores")
        self.assertEqual(len(result["table"]), 10)
        for row in result["table"]:
            n = 2*len(WIRING) if row["width"] else 2
            self.assertEqual((row["runs"], row["blocks"], row["trials"]), (n, 2*n, 16*n))
            self.assertEqual(row["retained"]["changed"], 2*n)
            self.assertEqual(row["all_context"], bool(row["width"]))
            self.assertEqual(row["all_combination"], bool(row["width"]))
        for row in summarize({7621:self.runs}, "unscaled")["table"]:
            self.assertNotIn("retained", row)
            self.assertNotIn("resources", row)

    def test_e6c_all_blocks_and_strict_advantage_required(self):
        a, b = SERIES["E6c"]
        self.assertIsNone(hypothesis({a:self.runs})["confirmed"])
        inputs = {a:self.runs, b:deepcopy(self.runs)}
        self.assertTrue(hypothesis(inputs)["confirmed"])
        run = inputs[b][300, 16384, 93]
        run["unscaled"]["shift"] = deepcopy(run["scores"]["shift"])
        h = hypothesis(inputs)
        self.assertFalse(h["confirmed"])
        self.assertEqual(h["passed"], 11)

    def test_incomplete_or_duplicated_archive(self):
        records = list(self.runs.values())
        with TemporaryDirectory() as work:
            folder = Path(work)
            with self.assertRaisesRegex(ValueError, "grid"):
                grid(records[:-1]+records[:1], folder)
            with self.assertRaisesRegex(ValueError, "raw files"):
                grid(records, folder)
            for tau, width, seed in PLAN:
                (folder/f"n{width}-s{seed}-t{tau}.json.gz").touch()
            self.assertEqual(grid(records, folder), self.runs)

    def test_checksum_and_results_must_match(self):
        with TemporaryDirectory() as work:
            path = Path(work)/"sample.json.gz"
            journal.store(path, dict(measurements=dict(width=256)))
            digest = journal.fingerprint(path)
            with self.assertRaisesRegex(ValueError, "results differ"):
                inspect(path, dict(raw=digest, width=0), {}, [], KEYS, False)
            journal.store(path, dict(measurements=dict(width=0)))
            with self.assertRaisesRegex(ValueError, "changed raw"):
                inspect(path, dict(raw=digest, width=0), {}, [], KEYS, False)

    def test_unit_gain_and_scores_are_checked_even_after_rehashing(self):
        run = self.runs[300, 256, 92]
        run.update(gain=1.0, neurons=CORE+256, edges=2130+3*256, routes=24, context_edges=0,
                   scores=deepcopy(run["blocked"]))
        meta = dict(hidden=16384, wiring=91, motor_tau=300)
        goals = [None]*PRACTICE + targets()*2
        trace = [dict(hidden=256, neurons=CORE+256, routes=24, synapses=run["edges"], context_edges=0,
                      active=[], edges=[81]*24+[80]*2,
                      start=1+i*600, end=600+i*600, choice=None, drive=[0]*26, spikes=[],
                      **dict.fromkeys(FROZEN, 0)) for i in range(len(goals))]
        rows = [dict(net=n, slot=i%6, expected=goals[i], copy=None) for i, n in enumerate(trace)]
        raw = dict(measurements=run, training=trace[:PRACTICE], tests=trace[PRACTICE:],
                   unscaled=deepcopy(trace[PRACTICE:]), blocked=trace[PRACTICE:])
        with TemporaryDirectory() as work:
            path = Path(work)/"sample.json.gz"

            def validate():
                journal.store(path, raw)
                inspect(path, dict(run, raw=journal.fingerprint(path)), meta, rows, KEYS, True)

            validate()
            run["gain"] = 0.5
            with self.assertRaisesRegex(ValueError, "wrong gain"):
                validate()
            run["gain"] = 1.0
            run["scores"]["zoom"]["quiet"] = 0
            with self.assertRaisesRegex(ValueError, "scores differ"):
                validate()
            raw["unscaled"][0]["drive"][1] = 0.1
            with self.assertRaisesRegex(ValueError, "unit gain"):
                validate()

    def test_motor_threshold_copy_and_frozen_state(self):
        run = dict(width=0, neurons=CORE, routes=24, edges=2130, context_edges=0)
        trace, rows = [], []
        for i in range(96):
            net = dict(hidden=0, neurons=CORE, routes=24, synapses=2130, context_edges=0,
                       active=[], edges=[81]*24+[80]*2,
                       start=10400001+i*600, end=10400600+i*600, choice=None,
                       drive=[0.25]+[0]*25, spikes=[], **dict.fromkeys(FROZEN, 0))
            trace.append(net)
            rows.append(dict(net=dict(net), slot=i%6, expected=targets()[i%48]))

        def result():
            return read_trace(trace, rows, KEYS, run, "tests", False)

        self.assertEqual(result()["zoom"]["quiet"], 8)
        trace[0]["choice"] = 0
        with self.assertRaisesRegex(ValueError, "winner"):
            result()
        trace[0]["drive"][0] = 0.26
        with self.assertRaisesRegex(ValueError, "copy spike"):
            result()
        trace[0]["movement"] = 0.01
        with self.assertRaisesRegex(ValueError, "plastic"):
            result()
