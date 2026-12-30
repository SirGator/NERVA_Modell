"""Distinguish a surviving learned dependence from a shared bias or an altered weight."""

from copy import deepcopy
from unittest import TestCase, skipUnless

from sensory_organization.temporal import simulate

from . import audit_question_shift as audit
from .budget_replay import verify_series
from .model import executable
from .question_memory import request
from .question_shift import GRIDS, SEEDS, designs, label, metrics, shifts, summary


class ThresholdStudies(TestCase):
    def test_only_the_diagnostic_series_enters_the_task_after_teaching(self):
        self.assertEqual(list(audit.SEEDS), SEEDS)
        self.assertEqual(set(GRIDS), set(audit.GRID))
        plans = designs()
        for arm in GRIDS:
            self.assertEqual(shifts(arm), list(audit.shifts(audit.GRID[arm]).values()))
            a, b = [request(31300, 1, plans[f"{arm}-flip-{r}"]) for r in ("previous", "opposite")]
            self.assertEqual(a | {"lessons": b["lessons"]}, b)
            self.assertEqual(a["lessons"][96:], b["lessons"][96:])
            self.assertNotIn("retrieval", a)
            self.assertEqual(sum(not any(v.values()) for v in shifts(arm)), 1)

    def test_a_return_requires_both_initial_successes_and_two_failed_controls(self):
        def answer(value):
            v = {k: value for k in ("internal", "transfer", "correct")}
            return {"first": v, "second": v}

        a = {"96": answer(63), "288": answer(3), "g0p0": answer(3), "g5p8": answer(60)}
        b = {"96": answer(55), "288": answer(4), "g0p0": answer(4), "g5p8": answer(29)}
        m = metrics(a, b, "g5p8", "correct")
        self.assertEqual(m["eligible"], 48)
        self.assertEqual(m["returned"], 16)
        self.assertEqual(m["both"], 16)
        self.assertEqual(m["lost"], 3)
        self.assertEqual(m["simple"], 52)
        grid = {"target": [(0, 0), (5, 8)]}
        plans = designs({"target": list(audit.shifts(grid["target"]).values())})
        data = {"31300": {k: a if k.endswith("previous") else b for k in plans}}
        d = summary(data, plans)
        self.assertEqual((d["counts"], d["means"]), audit.summarize(data, grid))

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_native_frozen_measurements_are_checked_independently(self):
        cases = [{"gate": 0.0, "prediction": 0.0}, {"gate": 0.4, "prediction": 0.55}]
        self.assertEqual(label(cases[1]), "g40p55")
        plan = designs({"target": cases})["target-original-previous"]
        job = request(31300, 0, plan)
        job["lessons"] = job["lessons"][:4]
        job["observe"] = [2]
        job["probes"] = job["probes"][:6] + job["probes"][-1:]
        data = simulate(executable(), job)["response"]
        self.assertEqual(verify_series(data, shifts=cases)["thresholds"], 128)
        with self.assertRaises(ValueError):
            verify_series(data)
        for key in ("levels", "step", "unchanged_contacts", "shift", "tests"):
            bad = deepcopy(data)
            row = bad["threshold_probes"][1]
            if key == "levels":
                row[key][32] += 0.01
            elif key == "shift":
                row[key]["gate"] = 0.3
            elif key == "tests":
                row[key][0]["changes"][1] = 1
            else:
                row[key] -= 1
            with self.assertRaises(ValueError):
                verify_series(bad, shifts=cases)
