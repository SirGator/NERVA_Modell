import unittest

from .analysis import CUTS, PHASES, readout
from .effects import interval, samples
from .study import ARMS, ENTRY_ARMS, design, request
from .transfer import measure


class Selectivity(unittest.TestCase):
    def test_loss_then_recovery_and_stable_identity(self):
        hits = {name: {"a": {1, 2, 3, 4, 5}, "b": set()} for name in PHASES + CUTS}
        hits["pre"]["a"] = {5}
        hits["b01"] = {"a": {1, 4}, "b": {1, 2}}
        hits["b02"] = {"a": {2, 3, 4}, "b": {3}}
        for name in ("b16", "quiet", "interference", *CUTS):
            hits[name]["b"] = {6, 7}
        hits["quiet"]["b"] = {6}
        hits["omit"] = {"a": {4}, "b": {7}}
        ids, counts, steps = readout(hits)
        self.assertEqual(ids["new_a"], {1, 2, 3, 4})
        self.assertEqual(ids["new_b"], {6, 7})
        self.assertEqual(ids["first_both"], {1})
        self.assertEqual(ids["first_reverse"], {2})
        self.assertEqual(ids["first_silent"], {3})
        self.assertEqual(ids["recovered"], {1, 2, 3})
        self.assertEqual(ids["robust_a"], {4})
        self.assertEqual(ids["held_b"], {6})
        self.assertEqual(counts["held_joint"], 1)
        self.assertEqual(counts["robust_joint"], 0)
        self.assertEqual(steps[1]["first_both"], 0)
        self.assertEqual(steps[-1]["uninterrupted"], 1)

    def test_interventions_and_repetition(self):
        for cohort, arms in (("one", ARMS), ("three", ENTRY_ARMS)):
            jobs = {}
            for s in list(design(cohort))[:len(arms)]:
                job, tags = request(s, [])
                jobs[s["arm"]] = job
                self.assertEqual(sum(f["probe"] for f in job["frames"]), 50)
                for frame, (stage, tag) in zip(job["frames"], tags, strict=True):
                    if frame["prune"] or frame["form"]:
                        self.assertTrue(stage.startswith("b") and tag == "train")
                    if frame["probe"]:
                        self.assertFalse(frame["drive"])
                self.assertEqual(job["frames"][:24], jobs["fixed"]["frames"][:24])
                learning = [f["pulses"] for f in job["frames"] if f["drive"]]
                self.assertEqual(learning[0] == learning[16], s["arm"].startswith("repeat"))

    def test_positive_projection_and_omission(self):
        rows = [[1., -2., 4.], [2., -2., 3.]] * 6
        rows[4] = [1., -1., 4.]
        data, _ = measure({"ports": [0, 1, 2]}, {"currents": rows, "events": []}, [])
        self.assertEqual((data["equal_move"], data["dose"], data["removed"]), (1, 10., 3.))

    def test_crossed_ratios_and_missing_denominators(self):
        rows = [dict(seed=s, family=f, hits=f, n=1 + f) for s in range(2) for f in range(2)]
        values = samples(rows, "hits", "n")
        self.assertAlmostEqual(values[0], 1 / 3)
        self.assertEqual(interval(values - values)["hi"], 0.)
        rows = [dict(r, n=0) for r in rows]
        result = interval(samples(rows, "hits", "n"))
        self.assertIsNone(result["delta"])
        self.assertEqual(result["undefined"], 4000)
        with self.assertRaises(ValueError):
            samples(rows[1:], "hits")


if __name__ == "__main__":
    unittest.main()
