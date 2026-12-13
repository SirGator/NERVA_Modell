from copy import deepcopy
import unittest

from . import follow_inhibition as check


def response(keys, active, impulses, us=1):
    tick = dict(relay=[0], core=[1], traffic=[2], motor_arrivals=[1], copy=[False],
                signature=["a"], inhibition=int(active), us=us)
    return dict(quiet=dict(connected=active, fired=[True, False]), prediction={}, local={},
                visual_trace=[], keys=keys, motor=[impulses], bins=[tick])


class FollowInhibitionTest(unittest.TestCase):
    def test_only_first_free_image_after_change_with_preserved_copy(self):
        for spec in check.lab.schedule():
            arm, part, trial, first, task = spec
            for pending in ([], ["ret"]):
                row = dict(i=trial*17+9, arm=arm, trial=trial, episode=part, slot=9, task=task,
                           stage="second", role="own", sent=[], executed=pending, external=[], perturb=[],
                           image="changed text", sensor="recorded sensor", net=dict(keys=[]))
                case = check.follow_up(row, spec, pending)
                self.assertEqual((case["image"], case["sensor"], case["pending"]),
                                 ("changed text", "recorded sensor", pending))
                self.assertEqual(case["repeated"], first%2 == task%2)
                for change in (dict(slot=8), dict(slot=10), dict(task=first), dict(stage="first"),
                               dict(role="preview"), dict(executed=["x"]), dict(external=["a"]),
                               dict(sent=["l"]), dict(i=row["i"]+1)):
                    with self.assertRaises(ValueError):
                        check.follow_up(dict(row, **change), spec, pending)

    def test_any_key_is_distinct_from_correct_start_and_from_tie(self):
        local = response([], True, 0)
        row = dict(task=18, sent=[], net=deepcopy(local))
        row["net"]["bins"][0]["us"] = 20
        for keys, shots in ((["l"], 1), (["p"], 1), ([], 2), ([], 0)):
            out = check.compare(row, local, response(keys, False, shots))
            self.assertEqual(out["available"], bool(keys))
            self.assertEqual(out["suppressed"], bool(keys))
            self.assertEqual(out["suppressed_correct"], keys == ["l"])
            self.assertEqual(out["impulse_difference"], shots)

    def test_reject_changed_observation_or_non_reproduced_motor_activity(self):
        local, other = response([], True, 0), response(["p"], False, 1)
        row = dict(task=19, sent=[], net=local)
        for old, new in ((dict(local, motor=[1]), other), (local, dict(other, prediction={"x":1})),
                         (local, local)):
            with self.assertRaises(ValueError):
                check.compare(row, old, new)
        with self.assertRaises(ValueError):
            check.compare(dict(row, sent=["p"]), local, other)
        other["bins"][0]["motor_arrivals"] = [3]
        with self.assertRaises(ValueError):
            check.compare(row, local, other)

    def test_no_current_means_identical_replays(self):
        net = response(["l"], False, 1)
        net["quiet"]["fired"] = [False, False]
        row = dict(net=net, sent=["l"], task=18)
        same = check.compare(row, net, deepcopy(net))
        self.assertTrue(same["available"])
        self.assertFalse(same["suppressed"])
        with self.assertRaises(ValueError):
            check.compare(row, net, dict(net, keys=["p"]))

    def test_counts_use_first_free_window_once_per_case(self):
        cases = []
        for keys, reason, shots in ((["l"], "choice", 1), (["p"], "choice", 1), ([], "tie", 2)):
            local = response([], True, 0)
            control = response(keys, False, shots)
            diff = check.compare(dict(net=local, sent=[], task=18), local, control)
            cases.append(dict(target="l", local=dict(local, reason="silent", impulses=0),
                              open=dict(control, reason=reason, impulses=shots), comparison=diff))
        result = check.totals(cases)
        self.assertEqual((result["cases"], result["available"], result["suppressed_correct"]), (3, 2, 1))
        self.assertEqual((result["open"]["correct"], result["open"]["tie"], result["open"]["impulses"]),
                         (1, 1, 4))
        self.assertEqual(result["local"]["silent"], 3)


if __name__ == "__main__":
    unittest.main()
