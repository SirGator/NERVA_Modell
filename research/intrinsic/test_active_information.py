"""E-31: active choice, physical controls and the E-30 alias."""
from fractions import Fraction as F
from itertools import product
import unittest

from . import active_information as model
from . import delayed_sensor as e26


class ActiveInformation(unittest.TestCase):
    def test_all_candidate_sets_and_visible_sites(self):
        counts = model.selection()
        self.assertEqual(counts["candidate_sets_with_masks"], 127 * 64)
        self.assertEqual(counts["worlds"], 7 * 64 * 64)
        self.assertEqual(counts["resolved"] + counts["unresolved"], counts["worlds"])
        self.assertGreater(counts["unresolved"], 0)

    def test_gain_counts_pairs_and_predicts_mean_elimination(self):
        self.assertEqual(model.gain(model.ALL, model.REST), 0)
        for action in model.PORTS:
            removed = 0
            for h in model.ALL:
                reply = model.decode(action, model.trial(h, action), model.calibration(0))
                left = model.retain(model.ALL, action, reply)
                self.assertIn(h, left)
                removed += len(model.ALL) - len(left)
            self.assertEqual(removed, 30)
            self.assertEqual(removed, 2 * model.gain(model.ALL, action))

    def test_equal_drives_break_ties_once_and_certainty_closes_the_gate(self):
        candidates = (("A", 2), ("B", 3))
        self.assertEqual([model.drive(candidates, a) for a in model.PORTS], [1, 1])
        self.assertEqual(model.choose(candidates), "A")
        self.assertEqual(model.choose(candidates, model.VISIBLE - {("A", 2)}), "B")
        self.assertEqual(model.drive((("B", 3),), "B"), 1)
        self.assertEqual(model.choose((("B", 3),)), model.REST)

    def test_self_stops_and_switches_only_if_needed(self):
        for truth in model.ALL:
            actions = []

            def read(port):
                actions.append(port)
                return model.trial(truth, port)

            result = model.explore(read, model.calibration(0), budget=10)
            self.assertEqual(actions, ["A"] if truth[0] == "A" else ["A", "B"])
            self.assertEqual(result["status"], "resolved")
            self.assertEqual(result["remaining"], (truth,))
            self.assertTrue(all(s["after"] < s["before"] for s in result["steps"]))

    def test_ambiguity_can_require_quiet(self):
        for candidates, visible, status in (
            ((), model.VISIBLE, "conflict"),
            ((model.OFF,), model.VISIBLE, "resolved"),
            (model.ALL, frozenset(), "unresolved"),
            ((model.OFF, ("A", 3)), model.VISIBLE - {("A", 3)}, "unresolved"),
        ):
            result = model.explore(self.fail, model.calibration(0), candidates, visible=visible)
            self.assertEqual(result["status"], status)
            self.assertEqual(result["steps"], [])
        self.assertEqual(model.explore(self.fail, model.calibration(0), budget=0)["remaining"],
                         model.ALL)

    def test_contrast_uses_both_error_bounds_and_either_missing_sample(self):
        bounds = (F(0), F(0))
        pair = (F(0), e26.MID + e26.EPS)
        self.assertEqual(e26.reference(pair[1], 0, bounds), 1)
        self.assertEqual(model.decode("A", [pair, (None, 1), (0, None)], bounds), (None,) * 3)
        self.assertEqual(model.decode("B", [pair] * 3, None), (None,) * 3)

    def test_matched_background_cancels_even_if_it_changes_over_time(self):
        for channel, truth, port in product((0, 1), model.ALL, model.PORTS):
            bounds = model.calibration(channel)
            self.assertEqual(bounds[1] - bounds[0] + 4 * e26.EPS, F(7, 16))
            pairs = model.trial(truth, port, channel)
            moved = [(a + k, b + k) for (a, b), k in zip(pairs, (5, -12, 19), strict=True)]
            expected = tuple(int(truth == (port, d)) for d in model.TIMES)
            self.assertEqual(model.decode(port, moved, bounds), expected)

    def test_unexpected_dropout_is_not_a_negative_measurement(self):
        truth = ("A", 2)
        visible = model.VISIBLE - {truth}
        bounds = model.calibration(0)
        failed = model.explore(lambda a: model.trial(truth, a, visible=visible), bounds, budget=8)
        masked = model.explore(lambda a: model.trial(truth, a), bounds, visible=visible)
        for result in (failed, masked):
            self.assertEqual(result["remaining"], (model.OFF, truth))
            self.assertEqual(result["status"], "unresolved")
            self.assertEqual(len(result["steps"]), 2)
        self.assertEqual(failed["steps"][0]["port"], "A")
        self.assertEqual(masked["steps"][0]["port"], "B")

    def test_all_analog_error_corners_and_fixed_schedules(self):
        result = model.analog()
        self.assertEqual(result["runs"], 7 * 2 * 64)
        self.assertEqual(result["correct"], result["runs"])
        self.assertEqual(result["pulses"], (3 + 2 * 4) * 2 * 64)
        self.assertEqual(result["fixed_correct"],
                         {"quiet": 0, "AA": 384, "AB": 896, "BA": 896, "BB": 384})

    def test_single_remaining_gap_drives_the_specific_port(self):
        rows = model.targeted()
        self.assertEqual(len(rows), 12)
        for row in rows:
            self.assertEqual(row["initial"]["remaining"], (model.OFF, row["missing"]))
            self.assertEqual(len(row["initial"]["steps"]), 2)
            self.assertEqual(row["still_blocked"], model.REST)
            self.assertEqual(row["active"]["remaining"], (row["truth"],))
            self.assertEqual(row["active"]["steps"][0]["port"], row["missing"][0])
            self.assertEqual(row["active"]["steps"][0]["gain"], 1)
            self.assertEqual(sum(row["fixed_correct"].values()), 1)
        for port in model.PORTS:
            self.assertEqual(sum(r["fixed_correct"][port] for r in rows), 6)

    def test_alias_identified_only_with_the_assumed_external_link(self):
        rows = model.alias_replay()
        self.assertEqual(len(rows), 18)
        for row in rows:
            for phase, d, options in zip(row["phases"], row["physical"], ((1, 3), (1, 2)),
                                         strict=True):
                self.assertEqual(phase["passive"], (model.OFF, *product(model.PORTS, options)))
                truth = (row["route"], d) if row["route"] else model.OFF
                self.assertEqual(phase["remaining"], (truth,))

    def test_echo_and_context_drift_can_fake_a_path(self):
        data = model.controls()
        self.assertEqual(data["without_echo_correction"], (("A", 1),))
        self.assertEqual(data["corrected"]["remaining"], (model.OFF,))
        self.assertTrue(data["same_readings"])
        self.assertEqual(data["drift"]["remaining"], (("A", 2),))
        self.assertEqual(data["double"]["status"], "conflict")
        self.assertEqual(data["double"]["remaining"], ())
        self.assertEqual(len(data["double"]["steps"]), 1)


if __name__ == "__main__":
    unittest.main()
