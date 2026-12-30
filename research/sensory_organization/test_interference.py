from copy import deepcopy
from itertools import product
from unittest import TestCase

from .interference import LEARNING, WORLDS, build, designs, score
from .relearning import PANEL
from .trials import targets


class Partition(TestCase):
    def test_only_learning_gate_can_vary(self):
        for swap, w in product((0, 1), WORLDS):
            jobs = []
            for mode in LEARNING:
                job = build(29820, w, designs()[f"{swap}-{mode}"])
                self.assertEqual(
                    job.pop("partition"),
                    {"after": 72, "learning": mode, "compare": [108] if mode == "both" else []},
                )
                self.assertEqual(len(job["lessons"]), 120)
                self.assertEqual(job["at"], [0, 36, 72, 108, 120])
                self.assertNotIn("intervention", job)
                jobs.append(job)
            self.assertTrue(all(j == jobs[0] for j in jobs))

    def test_losses_remain_paired_when_replacements_are_learned(self):
        seed = 29823

        def perfect(w):
            replies = []
            for role, _, i in PANEL:
                motor = [0] * 32
                motor[8 * targets(seed, w)[2 * (role == "b") + i]] = 801
                replies.append({"motor": motor})
            return {"responses": replies}

        p = {w: {t: perfect(w) for t in (36, 72, 108)} for w in WORLDS}
        for step, side in ((72, 0), (108, 1)):
            for idx, (role, _, i) in enumerate(PANEL):
                if i == side and role == "a":
                    for w in WORLDS:
                        p[w][step]["responses"][idx] = {"motor": [0] * 32}
        now = deepcopy(p)
        for k, r in enumerate(PANEL):
            if r[0] == "b":
                now[0][108]["responses"][k] = {"motor": [1] * 32}
        r = score(seed, p, now, 108)
        self.assertEqual(r["a"], 0.5)
        self.assertEqual(r["a_kept"], 0)
        self.assertEqual(r["back"], 0.5)
        self.assertEqual(r["a_lost"], 0.5)
        self.assertEqual(r["a_gained"], 0.5)
        self.assertEqual(r["b_lost"], 0.5)
        self.assertEqual(r["b_gained"], 0)
        self.assertEqual(r["b_kept"], 0.5)
        self.assertEqual(r["both"], 0.5)
