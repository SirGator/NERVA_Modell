"""Exercise controls for an attenuated target competing against a full visual stimulus."""

from collections import Counter
from copy import deepcopy
from unittest import TestCase

from . import basal_test as study
from . import basal_test_audit as audit
from .cohort import records


class BasalSelection(TestCase):
    def test_matched_arms_differ_only_in_strength(self):
        plans = study.designs()
        self.assertEqual(len(plans), 6)
        reference = deepcopy(plans["opposite"])
        self.assertEqual(reference["config"]["competition"]["inhibition"], 0.75)
        reference["config"]["competition"]["inhibition"] = 0.0
        self.assertEqual(reference, plans["zero"])
        reference["config"]["threshold"] = 1.12
        self.assertEqual(reference, plans["tuned"])

    def test_one_stimulus_can_request_either_slot(self):
        seed = study.SEEDS[0]
        jobs = [study.build(seed, w, study.designs()["opposite"]) for w in (0, 1)]
        self.assertEqual(jobs[0]["probes"], jobs[1]["probes"])
        self.assertEqual(len(jobs[0]["probes"]), 265)
        self.assertEqual(jobs[0]["probes"][-1], {"cue": ()})
        self.assertTrue(all(not ({"effect", "label"} & p.keys()) for p in jobs[0]["probes"]))
        other = {
            "weak_target": "weak_other",
            "weak_other": "weak_target",
            "single": "empty",
            "empty": "single",
            "double": "double",
        }
        counts = Counter()
        for meta, probe in study.stimuli(seed):
            a, b = (study.task(seed, w, meta, probe) for w in (0, 1))
            self.assertEqual(a[0], other[b[0]])
            self.assertEqual(a[1:3], b[1:3][::-1])
            self.assertEqual(a[3].bit_count(), {"weak_target": 18, "empty": 0}.get(a[0], 24))
            counts.update([a[0], b[0]])
        self.assertEqual(counts, study.TRIALS)

    def test_silence_ties_and_irrelevant_commands(self):
        empty = study.score(0, None, 1, 0)
        self.assertEqual((empty["silent"], empty["correct"]), (1, 1))
        self.assertEqual(study.score(0, 0, 1, 1)["correct"], 0)
        tied = study.score(257 << 608, 0, 1, 1)
        self.assertEqual((tied["silent"], tied["tie"], tied["wrong"]), (0, 1, 0))
        action = (0b111 << 616) | (0b11 << 608)
        self.assertEqual(study.score(action, 0, 1, 0)["rival"], 1)
        self.assertEqual(study.score(action, None, 1, 0)["wrong"], 1)
        self.assertEqual(study.score(action, 1, 0, 0)["hit"], 1)
        self.assertEqual(study.score(action | 1 << 480, 1, 0, 1)["exact"], 1)
        self.assertEqual(study.score(action | 3 << 480, 1, 0, 1)["extra"], 1)

    def test_paired_averages_and_resampling_use_whole_starts(self):
        def row(n):
            return {"weak_target": {"correct": n}}

        starts = {str(j): {"opposite": row(108), "zero": row(36)} for j in range(24)}
        result = study.paired(starts, "zero", "weak_target", True)
        self.assertEqual(result["wins_ties_losses"], [24, 0, 0])
        self.assertEqual(result["interval_pp"], [50, 50])
        starts["0"]["zero"] = row(108)
        starts["1"]["zero"] = row(144)
        result = study.paired(starts, "zero", "weak_target")
        self.assertEqual(result["wins_ties_losses"], [22, 1, 1])
        self.assertAlmostEqual(result["difference_pp"], 100 * (22 * 72 - 36) / (144 * 24))

    def test_all_reconstructed_panels_are_unambiguous(self):
        for seed in study.SEEDS:
            encoded = set()
            for _, probe in study.stimuli(seed):
                pair = {v["at"]: study.temporal.mask(v["cue"]) for v in probe["frames"]}
                encoded.add(
                    (study.temporal.mask(probe["cue"]), pair.get(2400, 0), pair.get(3600, 0))
                )
            self.assertEqual(encoded, set(audit.trials(seed)))
            self.assertEqual(len(encoded), 264)

    def test_archive_rejects_learning_and_changed_teacher(self):
        from pathlib import Path

        path = Path(__file__).parent / "results" / "basal-test.jsonl.xz"
        row = next(records(path))
        args = study.SEEDS[0], study.designs()["opposite"]
        study.check_family(*args, row["records"])
        changes = deepcopy(row["records"])
        changes[0]["response"]["tests"][0]["changes"][1] = 1
        with self.assertRaises(ValueError):
            study.check_family(*args, changes)
        teacher = deepcopy(row["records"])
        lesson = next(
            t
            for t in teacher[0]["response"]["training"]
            if any(tick == 6201 for tick, _ in t["events"])
        )
        lesson["events"] = [event for event in lesson["events"] if event[0] != 6201]
        with self.assertRaises(ValueError):
            study.check_family(*args, teacher)
