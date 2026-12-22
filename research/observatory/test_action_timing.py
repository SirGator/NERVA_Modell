import unittest

from . import journal
from .action_timing import contrast, displaced


class ActionTimingTests(unittest.TestCase):
    def test_only_the_exposure_copies_move_and_blocked_motion_follows_its_copy(self):
        steps = [journal.observation(str(i), keys, blocked)
                 for i, (keys, blocked) in enumerate((
                     ([], None), (["a"], None), (["kp_2"], "kp_2"),
                     (["w"], None), (["kp_4"], None), (["b"], None),
                 ))]
        changed = displaced(steps, exposure=4, shift=1)
        self.assertEqual(changed[0], steps[0])
        self.assertEqual(changed[4:], steps[4:])
        self.assertEqual([x["frame"] for x in changed], [x["frame"] for x in steps])
        self.assertEqual(changed[1], {"frame": "1", "feedback": ["kp_2"], "blocked_motion": "kp_2"})
        self.assertEqual(changed[2], {"frame": "2", "feedback": ["w"]})
        self.assertEqual(changed[3], {"frame": "3", "feedback": ["a"]})
        for exposure, shift in [(4, 0), (4, 3), (6, 1)]:
            with self.assertRaises(ValueError):
                displaced(steps, exposure=exposure, shift=shift)

    def test_pointer_and_keyboard_changes_are_distinct(self):
        a = dict(intact=dict(responses=[[dict(keys=["a", "kp_2"], motor=[3, 5])],
                                        [dict(keys=["a", "kp_4"], motor=[9, 2])]]))
        b = dict(intact=dict(responses=[[dict(keys=["b", "kp_2"], motor=[5, 6])],
                                        [dict(keys=["a", "kp_6"], motor=[1, 4])]]))
        self.assertEqual(contrast(a, b), dict(windows=2, different_keys=2,
                                              different_pointer=1, motor_l1=13))
