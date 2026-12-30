from unittest import TestCase

from sensory_organization.temporal import pack, trace

from .audit_reacquisition_confirmation import paired
from .reacquisition import STEPS, build, designs, stable, summary
from .reacquisition_confirmation import PAIRS, SEEDS, differences, selection
from .reacquisition_confirmation import designs as confirmed


class LearningCurves(TestCase):
    def test_short_controls_match_all_384_recent_exercises(self):
        for w in range(2):
            trials = {name: build(30730, w, spec) for name, spec in confirmed().items()}
            for name, other in PAIRS:
                short = trials[name + "_only"]
                self.assertEqual(len(short["lessons"]), 384)
                self.assertEqual(short["observe"], list(range(192, 384, 24)))
                for related in (name, other):
                    self.assertEqual(trials[related]["lessons"][96:], short["lessons"])
                self.assertEqual(trials["fresh"]["lessons"], short["lessons"][192:])

    def test_intersection_and_contrasts_include_empty_starts(self):
        def history(previous, zero, last):
            observed = {str(t): {"correct": last} for t in STEPS}
            observed["-192"] = {"correct": previous}
            observed["0"] = {"correct": zero, "opposite": 7, "alternate": 7}
            return {"masks": observed}

        starts = {}
        matched = {}
        for i, n in enumerate(SEEDS):
            s = {"fresh": history(0, 4, 0)}
            for name, other in PAIRS:
                s[name] = history(15 if i else 0, 0, 3)
                s[other] = history(0, 0, 2)
                s[name + "_only"] = history(0, 2, 1)
            starts[str(n)] = s
            matched[str(n)] = {name: selection(s, name, other) for name, other in PAIRS}
        self.assertEqual(matched["30781"]["rule"]["eligible"], 1)
        self.assertIsNone(matched["30780"]["motor"]["experienced"])
        comparisons = differences(matched)
        self.assertEqual(comparisons["rule-opposing"]["eligible"], 23)
        self.assertEqual(comparisons["rule-fresh"]["observed"], 23)
        self.assertAlmostEqual(comparisons["motor-fresh"]["mean"], 23 / 24 * 15 / 16)
        self.assertEqual(comparisons["motor-same_dose"]["above_margin"], 0)
        result = {"starts": starts, "matched": matched, "comparisons": comparisons}
        paired(result)
        comparisons["motor-same_dose"]["mean"] = 0.1
        with self.assertRaises(ValueError):
            paired(result)

    def test_return_and_fresh_practice_agree_in_every_input_and_demonstration(self):
        for w in (0, 1):
            trials = {name: build(30730, w, spec) for name, spec in designs().items()}
            first = trials["fresh"]
            self.assertEqual(len(first["lessons"]), 192)
            self.assertEqual(len(first["probes"]), 157)
            self.assertEqual(first["observe"], list(range(0, 192, 24)))
            for key, trial in trials.items():
                self.assertEqual(trial["lessons"][-192:], first["lessons"])
                self.assertEqual(trial["probes"], first["probes"])
                self.assertEqual(trial["timed_visual"], first["timed_visual"])
                if key != "fresh":
                    self.assertEqual(trial["observe"], [96, *range(288, 480, 24)])
            for a, b in (("rule", "opposite"), ("motor", "alternate")):
                self.assertNotEqual(trials[a]["lessons"][:96], trials[b]["lessons"][:96])
                self.assertEqual(trials[a]["lessons"][96:], trials[b]["lessons"][96:])

    def test_first_sustained_crossing_and_missing_time(self):
        self.assertIsNone(stable([10, 16, 14, 16, 10, 14, 15, 12, 17]))
        self.assertEqual(stable([10, 16, 14, 16, 10, 14, 15, 16, 12]), 144)
        masks = {str(i): {"correct": (1 << 18) - 1} for i in STEPS}
        self.assertEqual(summary(masks)["area"], 1.0)
        self.assertEqual(summary(masks)["stable"], 0)
        masks["0"]["correct"] = 0
        self.assertEqual(summary(masks)["stable"], 24)
        self.assertEqual(summary(masks)["area"], 15 / 16)

    def test_record_progress_preserves_cell_ids_and_prevents_duplicate_spikes(self):
        probe = {"spikes": [(607, 7901), (670, 7301), (192, 7401)]}

        def encode(t):
            return pack(
                {
                    "training": [],
                    "tests": [],
                    "cells": 675,
                    "trajectory": [{"step": 0, "tests": [t]}],
                }
            )

        saved = encode(probe)["trajectory"][0]["tests"][0]
        self.assertEqual(trace(saved, 675)[0], (1 << 607) | (1 << 670) | (1 << 192))
        with self.assertRaises(ValueError):
            encode({"spikes": [(675, 1)]})
        with self.assertRaises(ValueError):
            encode({"spikes": [(1, 1), (1, 1)]})
