"""H219 checks on synthetic inputs. No archive, guest or network process."""
from collections import Counter
from itertools import product
import unittest
from unittest.mock import patch

from . import sensory_quiet as quiet


def example(sensor, stage="no_result", arm="silent", stable=False, paused=False):
    return dict(sensor=sensor, stage=stage, arm=arm, stable=stable, paused=paused)


class ContactTests(unittest.TestCase):
    def test_one_vote_per_image(self):
        self.assertEqual(quiet.twice([]), set())
        self.assertEqual(quiet.twice([[3, 3], [4, 4]]), set())
        self.assertEqual(quiet.twice([[3, 3], [], [4], [3], [3]]), {3})

    def test_saturated_sets_match_direct_counting(self):
        # All courses of four images over two fibres, with arbitrary outcomes.
        alphabet = (frozenset(), frozenset({1}), frozenset({2}), frozenset({1, 2}))
        for fields in product(alphabet, repeat=4):
            for flags in product((False, True), repeat=3):
                for lag in (0, 1):
                    for shift in range(3):
                        seen, confirmed = Counter(), Counter()
                        for i in range(3):
                            source = fields[i + 1 - lag]
                            seen.update(source)
                            if flags[(i + shift) % 3]:
                                confirmed.update(source)
                        expected = tuple({j for j, n in values.items() if n >= 2}
                                         for values in (seen, confirmed))
                        self.assertEqual(quiet.learn(fields, flags, lag, shift), expected,
                                         (fields, flags, lag, shift))

    def test_bad_alignment(self):
        for args in (([], []), ([set()], []), ([{1}], [True]), ([{1}, {2}], [True], 2),
                     ([{1}, {2}], [True], 1, -1), ([{1}, {2}], [True], 1, 1)):
            with self.subTest(args=args), self.assertRaisesRegex(ValueError, "time alignment"):
                quiet.learn(*args)

    def test_two_confirmations_survive_contradictions(self):
        flags = [True, False, True] + [False] * 100
        memory = quiet.learn([{1}] * (len(flags) + 1), flags)
        self.assertEqual(memory, ({1}, {1}))
        self.assertTrue(quiet.fires(quiet.activity(memory, {1}), 0))

    def test_new_inhibitor_can_suppress_old_response(self):
        early = quiet.learn([{1}, {1}, {1, 2}], [True, True])
        late = quiet.learn([{1}, {1}, {1, 2}, {1, 2}, set()], [True, True, False, False])
        self.assertEqual(quiet.activity(early, {1, 2}), dict(excite=1, inhibit=0))
        value = quiet.activity(late, {1, 2})
        self.assertEqual(value, dict(excite=1, inhibit=1))
        self.assertFalse(quiet.fires(value, 0))
        self.assertTrue(quiet.fires(value, 1))
        self.assertTrue(quiet.fires(quiet.activity(late, {1}), 0))

    def test_familiar_subset_and_inclusive_threshold(self):
        memory = (set(range(10)), {0})
        for field in (set(), {100}, {1, 2}):
            self.assertFalse(quiet.fires(quiet.activity(memory, field), 8))
        edge = quiet.activity(memory, set(range(9)) | {100})
        self.assertEqual(edge, dict(excite=1, inhibit=8))
        self.assertTrue(quiet.fires(edge, 8))
        self.assertFalse(quiet.fires(quiet.activity(memory, set(range(10))), 8))
        self.assertTrue(quiet.fires(quiet.activity(memory, {0, 100}), 0))


class EvaluationTests(unittest.TestCase):
    def test_first_result_is_one_window_after_submission(self):
        self.assertEqual([quiet.stage(i, 2) for i in range(5)],
                         ["through", "through", "through", "first_result", "later"])
        self.assertEqual(quiet.stage(1, 0), "first_result")
        self.assertEqual(quiet.stage(19, None), "no_result")

    def test_occurrences_are_separate_from_sensor_identity(self):
        probes = [example("a", "through"), example("a", "first_result", stable=True),
                  example("b", "later", paused=True), example("c", stable=True, paused=True),
                  example("a", arm="exact")]
        results = dict(a=dict(excite=1, inhibit=0), b=dict(excite=1, inhibit=8),
                       c=dict(excite=0, inhibit=0))
        strict = quiet.totals(probes, results, 0)
        self.assertEqual(strict["silent"], dict(n=4, active=2, stable=2, correct_stable=1, pauses=0,
                         stages=dict(through=[1, 1], first_result=[1, 1], later=[0, 1], no_result=[0, 1])))
        self.assertEqual(strict["exact"]["active"], 1)
        self.assertEqual(strict["tolerant"]["n"], 0)
        loose = quiet.totals(probes, results, 8)["silent"]
        self.assertEqual(loose["active"], 3)
        self.assertEqual(loose["correct_stable"], 1)
        self.assertEqual(loose["pauses"], 1)
        self.assertEqual(loose["stages"]["later"], [1, 1])

    def test_all_shifts_and_same_frame_control(self):
        fields = [{1}, {1}, {2}, {2}, {3}]
        flags = [True, True, False, False]
        records = quiet.evaluate(fields, flags, [example("a")], {"a": {1}, "b": {2}})
        self.assertEqual([(r["lag"], r["shift"]) for r in records],
                         [(1, 0), (1, 1), (1, 2), (1, 3), (0, 0)])
        self.assertEqual([r["confirmed"] for r in records], [1, 0, 1, 0, 0])
        self.assertEqual([r["counts"]["0"]["silent"]["active"] for r in records], [1, 0, 0, 0, 0])
        self.assertEqual(records[0]["responses"]["a"], dict(excite=1, inhibit=0))
        self.assertEqual(records[-1]["responses"]["a"], dict(excite=0, inhibit=0))
        for record in records:
            self.assertEqual("responses" in record, record["shift"] == 0)
            self.assertEqual(set(record["counts"]), {"0", "8"})

    def test_reject_incomplete_or_inconsistent_archive(self):
        from pathlib import Path
        root = Path("unused")
        with self.assertRaisesRegex(ValueError, "incomplete free windows"):
            quiet.inputs(root, [{"role": "preview"}], {})
        row = dict(i=0, role="own", trial=1, arm="silent", task=8, slot=1, episode=0,
                   sensor="old", after="new", sent=["l"])
        trial = dict(trial=0, task=8, intermediate=False)
        report = {"arms": {"silent": {"trials": [trial]}}}
        with self.assertRaisesRegex(ValueError, "trial reference"):
            quiet.inputs(root, [row], report)
        trial["trial"] = 1
        # One black frame with a contradictory record of a visual change.
        following = dict(image="new", net={"local": {"active": [1]}})
        with patch.object(quiet, "raster", return_value=quiet.np.zeros((800, 1280), quiet.np.int16)), \
                patch.object(quiet, "features", return_value=[(0, 0)]), \
                patch.object(quiet.k, "pixels", return_value=bytes(800 * 1280 * 3)), \
                self.assertRaisesRegex(ValueError, "successor mismatch"):
            quiet.inputs(root, [row, following], report)


if __name__ == "__main__":
    unittest.main()
