"""Cross-check the factorial coding, paired controls and stricter motor endpoint."""

import unittest
from copy import deepcopy
from itertools import combinations

import numpy as np

from sensory_organization.trials import read

from . import region_interaction as study


class Effects(unittest.TestCase):
    def test_native_arms_keep_strong_loop_and_toggle_only_local_pause(self):
        for mask in range(8):
            self.assertEqual(study.condition(mask), (8 + mask, "same"))
            self.assertEqual(study.condition(mask + 8), (8 + mask, "local"))

    def test_pure_interaction_and_additive_effects(self):
        # The second seed has the opposite interaction, so pooling seeds here would fail.
        additive = np.array([[m, 17 - m] for m in range(16)])
        data = additive + np.array([[1, -2] if mask & 12 == 12 else [0, 0] for mask in range(16)])
        for a, b in combinations(study.BITS, 2):
            on, off = study.interaction(data, a, b)
            np.testing.assert_array_equal(on - off, [1, -2] if (a, b) == (4, 8) else [0, 0])
        with self.assertRaises(ValueError):
            study.interaction(data, 4, 4)

    def test_fourth_difference_cancels_three_factor_and_lower_order_effects(self):
        data = np.array([[float(m & 7 == 7), m] for m in range(16)])
        data[15] += [1, -2]
        positive, negative = study.four_way(data)
        np.testing.assert_array_equal(positive - negative, [1, -2])

    def test_action_status_uses_all_four_reports(self):
        one = [1] * 4
        two = [1, 1, 1, 3]
        missing = [1, None, 1, 3]
        self.assertEqual(study.action_group(one, one), "one_key")
        self.assertEqual(study.action_group(two, two), "two_keys")
        self.assertEqual(study.action_group(missing, missing), "missing")
        self.assertEqual(study.action_group(one, two), "changed")
        self.assertEqual(study.action_group(missing, two), "changed")


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read(study.ARCHIVE)
        cls.metrics = study.check(cls.rows)

    def test_pairing_guards(self):
        for field, value in (("slow_cells", [0] * 4), ("pause", "same"), ("changed", -1)):
            altered = self.rows.copy()
            altered[8] = self.rows[8] | {field: value}
            with self.assertRaisesRegex(ValueError, "unpaired|unmatched"):
                study.check(altered)
        altered = self.rows.copy()
        altered[0] = deepcopy(self.rows[0])
        altered[0]["trials"][0]["parts"][3][0] = 9
        with self.assertRaisesRegex(ValueError, "receiver panel"):
            study.check(altered)

    def test_stable_choice_does_not_imply_single_channel(self):
        for double in (True, False):
            altered = self.rows.copy()
            altered[0] = deepcopy(self.rows[0])
            for t in altered[0]["trials"]:
                key = 3 if t["right"] else 1
                pulses = [[key, 10], [4 - key, 20]] if double else [[key, 10]]
                t["query"] = {"choice": key, "pulses": pulses}
            first = study.check(altered)[0]
            self.assertEqual(first["motor_80"], 1)
            self.assertEqual(first["strict_80"], int(not double))

    def test_reconstruct_all_contrasts_using_centered_dot_products(self):
        # Squared distance to L minus squared distance to R equals (R-L)·(2X-R-L).
        def side_margin(left, right, x):
            return sum((b - a) * (2 * v - a - b) for a, b, v in zip(left, right, x, strict=True))

        summary = study.summarize(self.rows)
        for gap in (16, 80):
            scores = {k: [] for k in ("part1", "context", "part3", "part4", "motor", "strict")}
            for record in self.rows:
                panel = {(t["row"], t["right"]): t for t in record["trials"] if t["gap_ms"] == gap}
                for part, key in enumerate(("part1", "context", "part3", "part4")):
                    left, right = (panel[2, side]["parts"][part] for side in (False, True))
                    passed = sum(
                        side_margin(left, right, panel[y, False]["parts"][part]) < 0
                        and side_margin(left, right, panel[y, True]["parts"][part]) > 0
                        for y in (1, 3)
                    )
                    scores[key].append(passed / 2)
                choices = [
                    {panel[y, side]["query"]["choice"] for y in (1, 2, 3)} for side in (False, True)
                ]
                both = choices in ([{1}, {3}], [{3}, {1}])
                scores["motor"].append(int(both))
                scores["strict"].append(
                    int(
                        both
                        and all(
                            c == t["query"]["choice"]
                            for t in panel.values()
                            for c, _ in t["query"]["pulses"]
                        )
                    )
                )
            for name, values in scores.items():
                key = f"{name}_{gap}"
                data = np.reshape(values, (24, 16))
                np.testing.assert_array_equal(data.mean(axis=0), summary["means"][key])
                for a, b in combinations(study.BITS, 2):
                    signs = [1 if bool(m & a) == bool(m & b) else -1 for m in range(16)]
                    result = summary["interactions"][key][f"{a}x{b}"]
                    self.assertEqual((data @ signs).mean() / 4, result["delta"])
                for m in (0, 14, 13, 11, 7):
                    delta = (data[:, 15] - data[:, m]).mean()
                    self.assertEqual(delta, summary["full_minus"][key][m]["delta"])

    def test_action_groups_reconstruct_paired_totals(self):
        for gap, groups in study.action_scores(self.rows).items():
            self.assertEqual(sum(row["n"] for row in groups.values()), 24 * 8 * 2)
            for i, status in enumerate(("off", "on")):
                independently = sum(2 * r[f"context_{gap}"] for r in self.metrics[i::2])
                self.assertEqual(sum(row[status] for row in groups.values()), independently)
            for row in groups.values():
                self.assertEqual(row["on"] - row["off"], row["gained"] - row["lost"])


if __name__ == "__main__":
    unittest.main()
