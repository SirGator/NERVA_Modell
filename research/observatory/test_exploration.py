import unittest

from .exploration import intervals


def windows(actions, images):
    return [dict(sent=keys, image=image, start=1 + i * 50, end=(i+1) * 50,
                 increase=0, decrease=0, formed=0)
            for i, (keys, image) in enumerate(zip(actions, images, strict=True))]


class ExplorationTests(unittest.TestCase):
    def test_novelty_and_revisits_are_measured_against_earlier_intervals(self):
        rows = windows([["kp_2"], ["kp_2"], [], ["kp_4"], ["kp_2"]],
                       ["a", "b", "b", "c", "d"])
        first, second, tail = list(intervals(rows, (16384, 31744), 2))
        self.assertEqual((first["new_patterns"], first["immediate_pattern_repeats"]), (1, 1))
        self.assertEqual((first["position_changes"], first["blocked_moves"]), (1, 1))
        self.assertEqual(first["displacing_directions"], {"kp_2": 1})
        self.assertEqual(first["changed_images_after_active"], 1)
        self.assertEqual(second["new_patterns"], 1)
        self.assertEqual(second["changed_images_after_idle"], 1)
        self.assertEqual(tail["returning_patterns"], 1)
        self.assertEqual(tail["recurring_first_block_patterns"], 1)
        self.assertEqual((tail["start_us"], tail["end_us"]), (201, 250))

    def test_equal_recorded_actions_have_an_effective_diversity_of_one(self):
        rows = windows([["a"], ["a"], ["a"]], ["x"]*3)
        block, = intervals(rows, (16384, 16384), 3)
        self.assertEqual(block["effective_patterns"], 1)

    def test_motion_cycles_ignore_keys_and_blocked_commands_across_blocks(self):
        rows = windows([["kp_2", "a"], ["kp_2", "d"], ["kp_8", "a"], ["kp_2", "b"]],
                       ["a", "b", "c", "d"])
        first, second = intervals(rows, (16384, 31743), 2)
        self.assertEqual(first["pointer_actions"], {"kp_2": 2})
        self.assertEqual(first["position_changes"], 1)
        self.assertEqual(first["position_cycle_returns"], 0)
        self.assertEqual(second["pointer_actions"], {"kp_2": 1, "kp_8": 1})
        self.assertEqual(second["position_changes"], 2)
        self.assertEqual(second["position_cycle_returns"], 2)

    def test_rejects_a_gap_in_model_time(self):
        rows = windows([[], []], ["a", "b"])
        rows[1]["start"] += 1
        with self.assertRaises(ValueError):
            list(intervals(rows, (16384, 16384), 2))
