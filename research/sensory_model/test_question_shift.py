"""Distinguish a surviving learned dependence from a shared bias or an altered weight."""

from copy import deepcopy
from unittest import TestCase, skipUnless

from sensory_organization.temporal import simulate

from . import audit_question_shift as audit
from . import audit_question_shift_confirmation as held_out
from . import question_shift_confirmation as confirmation
from .budget_replay import verify_series
from .model import executable
from .question_memory import request
from .question_shift import GRIDS, SEEDS, designs, label, metrics, shifts, summary


class ThresholdStudies(TestCase):
    def test_registered_counts_include_failed_starts_and_both_controls(self):
        plans = confirmation.designs()
        self.assertEqual(list(held_out.SEEDS), confirmation.SEEDS)
        grid = audit.shifts(held_out.GRID["target"])
        self.assertEqual(len(plans), 4)
        for p in plans.values():
            self.assertEqual(p["threshold_probes"], list(grid.values()))

        def result(reduction):
            def score(c, t):
                row = {"correct": (1 << c) - 1, "internal": 0, "transfer": (1 << t) - 1}
                return {"first": row, "second": row}

            starts = {}
            for i, n in enumerate(confirmation.SEEDS):
                a = 6 if i < 7 else 5 if i < 16 else 0
                b = 4 if i < 8 else 3 if i < 12 else 0
                if i == 0:
                    a -= reduction
                    b -= reduction
                control = 3 if i < 11 else 2 if i < 16 else 0
                main = {
                    "96": score(18, 9),
                    "288": score(0, 0),
                    "g0p0": score(0, 0),
                    "g0p55": score(a, b),
                    "g55p0": score(control, 0),
                    "g0p65": score(0, 0),
                }
                starts[str(n)] = {
                    k: main
                    if "-original-" in k
                    else main | {"g0p55": score(0, 0), "g55p0": score(0, 0)}
                    for k in plans
                }
            return {
                "starts": starts,
                "decisions": confirmation.decisions(starts),
                **summary(starts, plans),
            }

        yes, no = result(0), result(1)
        for sample in (yes, no):
            held_out.thresholds(sample)
        self.assertTrue(all(v["passed"] for v in yes["decisions"].values()))
        self.assertFalse(any(v["passed"] for v in no["decisions"].values()))
        with self.assertRaises(ValueError):
            held_out.thresholds(no | {"decisions": yes["decisions"]})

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
