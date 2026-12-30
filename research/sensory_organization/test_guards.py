from copy import deepcopy
from unittest import TestCase

from .audit_guards import audit_contacts, orders, recount_panel
from .guard_confirmation import build, designs
from .guards import validate


class Guards(TestCase):
    def test_future_mapping_is_absent_and_control_only_changes_permission(self):
        for swap in range(2):
            for branch in ("repeat", "other"):
                for w in range(4):
                    jobs = []
                    for spec in designs().values():
                        if spec["swap"] != swap or spec["branch"] != branch:
                            continue
                        job = build(30121, w, spec)
                        plan = job.pop("partition")
                        self.assertEqual((plan["after"], plan["compare"]), (72, []))
                        self.assertEqual(len(job["lessons"]), 108)
                        if branch == "other":
                            other = build(30121, w ^ 1, spec)
                            self.assertEqual(job["lessons"][:72], other["lessons"][:72])
                            self.assertNotEqual(job["lessons"][72:], other["lessons"][72:])
                        jobs.append(job)
                    self.assertEqual(len(jobs), 6)
                    self.assertTrue(all(j == jobs[0] for j in jobs))

    def test_selection_rejects_moved_weight_and_wrong_recipient(self):
        old = [0.5] * 1920
        new = old.copy()
        ids = [3, 12, 53, 66]
        for j in ids:
            new[j] = 0.375
        new[72] = 0.75
        spec = {"guard": {"kind": "decreased", "randomize": False, "since": 36}}
        example = {
            "guard": {"selected": ids, "past": old, "at_split": new},
            "series": [
                {"step": i, "change": [None, None, {"final_sum": sum(x)}]}
                for i, x in [(36, old), (72, new), (108, new)]
            ],
        }
        example["series"][-1]["guarded_motor"] = new.copy()
        self.assertEqual(validate(spec, example), 4)
        self.assertEqual(audit_contacts(4, example, "decreased"), 4)
        moved = deepcopy(example)
        moved["series"][-1]["guarded_motor"][3] = 0.25
        moved["series"][-1]["guarded_motor"][4] = 0.625
        with self.assertRaises(ValueError):
            validate(spec, moved)
        with self.assertRaises(ValueError):
            audit_contacts(4, moved, "decreased")
        pool = orders(4)
        spec["guard"]["randomize"] = True
        example["guard"]["selected"] = sorted(pool[0][:2] + pool[1][:1] + pool[2][:1])
        self.assertEqual(audit_contacts(4, example, "random"), 4)
        self.assertEqual(validate(spec, example), 4)
        example["guard"]["selected"] = [1, 2, 3, 66]
        with self.assertRaises(ValueError):
            validate(spec, example)
        example["guard"]["selected"] = sorted(pool[0][1:3] + pool[1][:1] + pool[2][:1])
        with self.assertRaises(ValueError):
            audit_contacts(4, example, "random")

    def test_correct_in_both_assignments_and_no_double_count(self):
        panels = [[{"motor": [0] * 32} for _ in range(25)] for _ in range(4)]
        for w in range(4):
            panels[w][18]["motor"][8 * (w % 2)] = 3
            panels[w][12]["motor"][8 * (2 + w // 2)] = 3
        self.assertEqual(recount_panel(range(4), panels, "d"), {(0, 0), (0, 1)})
        self.assertEqual(recount_panel(range(4), panels, "b"), {(0, 0), (0, 1)})
        panels[2][12]["motor"][0] = 100
        self.assertEqual(recount_panel(range(4), panels, "b"), {(0, 1)})
        self.assertEqual(recount_panel(range(4), panels, "a"), set())
