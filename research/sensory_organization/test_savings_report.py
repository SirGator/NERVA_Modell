from unittest import TestCase

from .savings_report import by_view, contrast, describe, history, lost


def status():
    return {"prior": 2, "acquired": 2, "pre_loss": 1, "after": 0, "aid": 1}


def observations(t):
    return {"counts": [0, 0, 1, 1, 2, 2, 0] if t == 24 else [0] * 7, "wait": t, "follow": 0}


class Confirmation(TestCase):
    def test_persistent_and_transient_failures_are_distinct(self):
        for key in ("prior", "pre_loss"):
            row = {"status": status()}
            self.assertTrue(lost(row))
            row["status"][key] = 2 if key == "pre_loss" else 0
            self.assertFalse(lost(row))
            self.assertTrue(lost(row, stable=False))

    def test_bounded_wait_and_area(self):
        a = observations(24)
        z = observations(None)
        x = history([a, z])
        self.assertEqual(x["mean"], 27)
        self.assertEqual(x["reached"], 1)
        self.assertEqual(x["censored"], 1)
        self.assertEqual(x["area"], 1 / 6)
        self.assertEqual(x["retained"], 0)

    def test_conditional_savings_keep_empty_seeds_and_paired_counts(self):
        a = observations(24)
        z = observations(None)

        def pair(t, u):
            return {"arms": {"repeat": {"ab": t, "fresh": u, "cb": t, "b": t}}}

        x = describe([[pair(a, z), pair(a, z)], [pair(z, a)], []], "repeat", True)
        diff = x["savings"]["fresh"]
        self.assertEqual(diff["mean"], 2)
        self.assertEqual(diff["contributing"], 2)
        self.assertGreater(diff["empty"], 0)
        self.assertEqual(diff["coverage"], 0.975)
        self.assertEqual(diff["decision"], "unresolved")
        self.assertEqual(x["savings"]["b"]["coverage"], 0.95)
        self.assertIsNone(contrast([0, 0], [0, 0])["mean"])
        self.assertEqual(contrast([6] * 8, [1] * 8)["decision"], "faster")
        self.assertEqual(contrast([-6] * 8, [1] * 8)["decision"], "slower")
        with self.assertRaises(ValueError):
            contrast([60, 0], [1, 1])

    def test_validation_does_not_choose_best_time_on_test_image(self):
        def row(view, t):
            return {
                "swap": 0,
                "background": 0,
                "side": 0,
                "view": view,
                "status": status(),
                "arms": {"new": {h: observations(t) for h in ("fresh", "b", "cb", "ab")}},
            }

        # For seed 3 the order is zoom2 for practice, joint for validation, bold for test.
        v = row("joint", 24)
        t = row("bold", None)
        t["arms"]["new"]["ab"]["counts"][4] = 2
        t["arms"]["new"]["ab"]["counts"][6] = 2
        self.assertEqual(by_view([[v, t]], [3])["ab"], {"n": 1, "reached": 1, "confirmed": 0})
        t["arms"]["new"]["ab"]["counts"][5] = 2
        self.assertEqual(by_view([[v, t]], [3])["ab"]["confirmed"], 1)
