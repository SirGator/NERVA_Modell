"""Contracts for the delay and routing experiment."""

from copy import deepcopy
from unittest import TestCase

from sensory_organization.temporal import build
from sensory_organization.trials import targets

from . import context_test as study
from . import context_test_audit as audit
from .cohort import batches, records


class ContextDesign(TestCase):
    def test_only_training_timing_and_paths_change_across_windows(self):
        plans = study.designs()
        self.assertEqual(len(plans), 4)
        standard = study.request(32500, 0, plans["window0-veto1"])
        for offset in (0, 600):
            for veto in (0, 1):
                task = study.request(32500, 0, plans[f"window{offset}-veto{veto}"])
                self.assertEqual(task["probes"], standard["probes"])
                cfg = deepcopy(task["timed_visual"])
                self.assertEqual(cfg["regulator"]["veto"], 1.2 * veto)
                self.assertEqual(cfg["paths"], [2400 + offset, 3600 + offset])
                cfg["regulator"]["veto"] = 1.2
                cfg["paths"] = [2400, 3600]
                self.assertEqual(cfg, standard["timed_visual"])
                for before, after in zip(standard["lessons"], task["lessons"], strict=True):
                    self.assertEqual(study.postpone(after, -offset), before)
        probes = standard["probes"]
        self.assertEqual(len(probes), 625)
        self.assertFalse(probes[-1]["cue"])
        for delay in (0, 150, 600, 1200):
            for a, b in zip(probes[:156], study.block(probes, delay), strict=True):
                self.assertEqual(a, study.postpone(b, -delay))

    def test_early_comparison_is_time_specific(self):
        def event(t, side):
            return [t, format(1 << (672 + side), "x")]

        self.assertEqual(study.compare_trace({"events": [event(7352, 0)]}), 0)
        self.assertEqual(study.compare_trace({"events": [event(7351, 1), event(9751, 0)]}), 2)

    def test_silence_alone_never_solves_the_task(self):
        probes = build(32500, 0, study.designs()["window0-veto1"])["probes"]
        values = [[0] * 625 for _ in range(2)]
        traces = [[{"events": []}] * 625 for _ in range(2)]
        result = study.score(32500, probes, values, traces, 600)
        self.assertEqual(result["counts"]["quiet"], 48)
        self.assertEqual(result["counts"]["present"], 0)
        self.assertEqual(result["counts"]["full"], 0)
        self.assertEqual(result["counts"]["transfer"], 0)
        self.assertIsNone(audit.answer(0))
        self.assertEqual(audit.answer(257 << 608), -1)

    def test_veto_must_leave_training_intact(self):
        data = {k: [{"training": [], "weights": []} for _ in range(2)] for k in study.designs()}
        for key in ("training", "weights"):
            altered = deepcopy(data)
            altered["window0-veto0"][1][key].append(1)
            with self.assertRaisesRegex(ValueError, "training"):
                study.matched(altered)


class Archive(TestCase):
    def test_all_delays_score_against_raw_signals_on_first_start(self):
        seed, rows = next(batches(records(audit.RESULTS / "context-test.jsonl.xz")))
        self.assertEqual(seed, 32500)
        self.assertEqual(len(rows), 4)
        for row in rows:
            spec = study.designs()[row["description"]["name"]]
            records_ = row["records"]
            values = study.check(seed, spec, records_)
            probes = build(seed, 0, spec)["probes"]
            data = [r["response"] for r in records_]
            traces = [r["tests"] for r in data]
            ports = dict(zip("imcx", targets(seed, 0), strict=True))
            for j, delay in enumerate(study.DELAYS):
                direct = audit.evaluate(data, ports, list(audit.panel(seed, True)), j * 156, delay)
                result = study.score(seed, probes, values, traces, delay)
                self.assertEqual(result["counts"], direct)
                for k, bits in result["masks"].items():
                    self.assertEqual(bits.bit_count(), direct[k])
            with self.assertRaisesRegex(ValueError, "timing"):
                study.check(seed, spec, [records_[0] | {"request": "bad"}, records_[1]])
