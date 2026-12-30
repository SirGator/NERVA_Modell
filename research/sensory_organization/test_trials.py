from unittest import TestCase

from .scores import choice, summarize, transition
from .trials import WORLDS, build, targets, validate_trace


class LearningTrials(TestCase):
    def test_trace_conservation(self):
        self.assertEqual(
            validate_trace(
                [[0, 351], [119, 352], [120, 400], [479, 1300]], {"parts": 2, "split_at": 120}
            ),
            {"spikes": [2, 2], "late": [1, 2], "inhibitory": [1, 1]},
        )
        self.assertEqual(
            validate_trace([[0, 351], [4, 352], [479, 1300]], {"parts": 2}),
            {"spikes": [2, 1], "late": [1, 1], "inhibitory": [1, 1]},
        )
        for r in ([[1, 2], [1, 3]], [[-1, 500]], [[480, 400]], [[3, 0]], [[1, 64001]]):
            with self.assertRaises(ValueError):
                validate_trace(r, {"parts": 1})

    def test_reverse_preserves_assignments_and_within_block_order(self):
        for world in WORLDS:
            x = build(29011, world, {"settings": {}})
            y = build(29011, world, {"settings": {}, "first": 1})
            self.assertEqual(x["probes"], y["probes"])
            self.assertEqual(x["lessons"], y["lessons"][36:] + y["lessons"][:36])

    def test_only_consequences_differ(self):
        jobs = [build(29002, w, {"settings": {}}) for w in WORLDS]
        for w, job in enumerate(jobs):
            self.assertEqual(job["at"], [0, 36, 72])
            self.assertEqual(job["probes"], jobs[0]["probes"])
            self.assertTrue(all(set(q) == {"cue"} for q in job["probes"]))
            for j, item in enumerate(job["lessons"]):
                ref = jobs[0]["lessons"][j]
                self.assertEqual(item["cue"], ref["cue"])
                self.assertEqual(item["effect"] != ref["effect"], bool(w & (1 if j < 36 else 2)))

    def test_silence_tie_and_late_error(self):
        spikes = [0] * 32
        self.assertEqual(choice({"motor": spikes}), -2)
        spikes[3], spikes[16] = 50, 150
        self.assertEqual(choice({"motor": spikes}, 100), 0)
        self.assertEqual(choice({"motor": spikes}), -1)
        spikes[17] = 300
        self.assertEqual(choice({"motor": spikes}), 2)

    def test_paired_switches_are_stricter_than_responding_to_the_picture(self):
        def answer(i):
            return {"motor": [int(j == 8 * i) for j in range(32)]}

        rows = []
        for w in WORLDS:
            correct = [answer(i) for i in targets(29001, w)] * 6
            guessed = [answer(i) for i in targets(29001, 0)] * 6
            rows.append([{"responses": x} for x in (guessed, correct, guessed)])
        result = summarize(rows, 29001)
        self.assertEqual((result["end"]["a"], result["end"]["a_both"]), (0.5, 0))
        self.assertEqual(result["first"]["full"], 1)
        self.assertEqual(result["retain_switches"]["lost"], 12)
        self.assertEqual(result["retain_items"]["kept"], 12)
        self.assertIsNone(transition({4: False}, {4: True})["rate"])
        with self.assertRaises(ValueError):
            transition({1: True}, {2: True})
