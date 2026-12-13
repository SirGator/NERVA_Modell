"""Temporal, optical and scoring controls for H230."""
import unittest

import numpy as np

from . import optical_successor as check


def frame(*active, quiet=False):
    return dict(optical=list(active), quiet=quiet)


class OpticalSuccessorTest(unittest.TestCase):
    def test_quiet_requires_an_empty_change_set(self):
        on = np.zeros((29, 1024), bool)
        a = np.zeros((5, 5), np.int16)
        b = a.copy()
        b[2, 2] = 100
        net = dict(local=dict(active=[]), prediction=dict(optical=[]))
        self.assertEqual(check.posts(check.observe(on, a, a, net)), [check.QUIET])
        self.assertEqual(check.posts(check.observe(on, a, a, net, first=True)), [])
        net["local"]["active"] = [1 << i for i in range(9)]
        self.assertEqual(check.posts(check.observe(on, a, b, net)), [])
        on[3, net["local"]["active"]] = True
        with self.assertRaises(ValueError):
            check.observe(on, a, b, net)
        net["prediction"]["optical"] = [3]
        self.assertEqual(check.posts(check.observe(on, a, b, net)), [3])

    def test_lags_do_not_wrap_or_add_first_image_to_same_time(self):
        frames = [frame(j) for j in range(5)]
        self.assertEqual(check.learn(frames, 0), {(j, j): 1 for j in range(1, 5)})
        self.assertEqual(check.learn(frames, 1), {(j, j+1): 1 for j in range(4)})
        self.assertEqual(check.learn(frames, 2), {(j, j+2): 1 for j in range(3)})

    def test_contacts_saturate_and_conflicts_are_retained(self):
        source, target = frame(2, 7), frame(4, 8)
        once = check.learn([source, target], 1)
        self.assertEqual(len(once), 4)
        self.assertEqual(check.predict(once, [2, 7]), [])
        obs = [source, target]*3 + [source, frame(quiet=True)]*2
        weights = check.learn(obs, 1)
        self.assertEqual(weights[2, 4], 2)
        self.assertEqual(check.predict(weights, [7]), [4, 8, check.QUIET])
        self.assertEqual(check.predict(weights, [2, 7]), [4, 8, check.QUIET])
        self.assertEqual(check.predict(weights, [4, 8]), [2, 7])
        self.assertFalse(any(x == check.QUIET for x, _ in weights))
        self.assertFalse(check.event(weights, source, target)["exact"])

    def test_no_recognition_and_no_prediction_are_separate_from_quiet(self):
        rows = [check.event({}, frame(), following) for following in
                (frame(quiet=True), frame(1), frame())]
        totals = check.totals(rows)
        self.assertEqual(totals["quiet"]["exact"], 0)
        self.assertEqual(totals["optical"]["exact"], 0)
        self.assertEqual(totals["unrecognized"]["exact"], 1)
        self.assertEqual(totals["all"], dict(n=3, predicted=0, exact=1))

    def test_observed_next_effect_and_task_are_independent(self):
        p, w, j = (check.PORTS.index(k) for k in "pwj")
        probes = {"keep": [dict(i=i, task=task, sent=[sent], current=frame(before),
                                following=frame(after)) for i,(task,sent,before,after) in
                           enumerate(((19,"p",p,j), (22,"p",p,w), (23,"j",j,w)))]}
        result = check.evaluate([frame(p), frame(w)]*2, probes, 1)["keep"]
        correct, wrong, unknown = result["rows"]
        self.assertTrue(correct["desired_exact"])
        self.assertFalse(correct["exact"])
        self.assertTrue(wrong["exact"])
        self.assertTrue(wrong["continuation_exact"])
        self.assertIsNone(wrong["desired_exact"])
        self.assertIsNone(unknown["continuation_exact"])
        self.assertIsNone(unknown["desired_exact"])
        self.assertEqual(result["totals"]["correct_start"]["desired"], 1)
        self.assertEqual(result["totals"]["other_start"]["continuation"], 1)
        self.assertEqual(result["totals"]["unknown_start"]["n"], 1)


if __name__ == "__main__":
    unittest.main()
