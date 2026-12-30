"""Cross the two recall protocols at the level of individual question pairs."""

from copy import deepcopy
from unittest import TestCase

from . import audit_question_paths as audit
from . import question_paths as study
from .question_memory import request


def entry(mask):
    values = {"correct": mask, "internal": mask, "transfer": mask & 511}
    return {"first": values, "second": values}


class MatchedRecall(TestCase):
    def test_only_the_measurement_differs(self):
        plans = study.designs()
        self.assertEqual(set(plans), audit.NAMES)
        self.assertEqual(study.SEEDS, list(audit.SEEDS))
        for key in plans:
            if key.endswith("-shift"):
                for w in (0, 1):
                    a = request(31580, w, plans[key])
                    b = request(31580, w, plans[key[:-5] + "cap"])
                    self.assertEqual(a.pop("threshold_probes"), [{"gate": 0.0, "prediction": 0.55}])
                    self.assertEqual(b.pop("retrieval"), {"question": 1.3})
                    self.assertEqual(a, b)

    def test_failure_in_both_controls_and_exact_overlap(self):
        x = {
            "96": entry(0b01111111),
            "288": entry(1),
            "g0p55": entry(0b10111111),
            "q130": entry(0b11010111),
        }
        y = x | {"288": entry(2), "g0p55": entry(0b10011111)}
        block = {
            f"target-{order}-{k}": v
            for order in ("original", "flip")
            for k, v in (("previous", x), ("opposite", y))
        }
        starts = {"31580": block}
        a = study.summarize(starts)
        self.assertEqual(audit.recount(starts), (a["counts"], a["means"]))
        hits = a["means"]["original"]["correct"]
        self.assertEqual(
            [
                hits[k]
                for k in ("initial", "eligible", "shift_only", "cap_only", "shared", "neither")
            ],
            [7, 5, 1, 1, 2, 14],
        )
        self.assertEqual(hits["shift_both"], 3)
        self.assertEqual(hits["cap_both"], 3)
        self.assertEqual(a["means"]["joint"]["transfer"]["cap_only"], 0)

    def test_registered_comparisons_need_both_count_and_breadth(self):
        def sample(n):
            return {
                str(i): {
                    v: {
                        "correct": {
                            "cap_only": count if v != "bold" else 0,
                            "shift_only": count if v != "joint" else 0,
                        }
                    }
                    for v, count in (
                        ("all", n[i]),
                        ("bold", n[i] - 1 if n[i] else 0),
                        ("joint", n[i] - 1 if n[i] else 0),
                    )
                }
                for i in range(24)
            }

        for net, want in (
            ([4] * 8 + [3] * 4 + [0] * 12, True),
            ([5] * 11 + [0] * 13, False),
            ([3] * 12 + [0] * 12, False),
        ):
            data = sample(net)
            decision = study.decisions(data)
            self.assertEqual(audit.thresholds(data), decision)
            self.assertTrue(all(v["passed"] == want for v in decision.values()))

    def test_no_join_if_training_or_motor_state_differs(self):
        record = {"training": [1], "trajectory": [2], "weights": [[1], [2], [3]]}
        for key in ("training", "trajectory", "weights", "motor"):
            altered = deepcopy(record)
            altered["retrieval"] = {"weights": deepcopy(record["weights"])}
            if key == "motor":
                altered["retrieval"]["weights"][1][0] = 42
            else:
                altered[key].append(99)
            with self.assertRaisesRegex(ValueError, "motor connections"):
                study.join(
                    31580, {"records": [{"response": record}]}, {"records": [{"response": altered}]}
                )
