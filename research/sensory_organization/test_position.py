from collections import Counter
from itertools import product
from unittest import TestCase

from .position import (
    BITS,
    PAIRS,
    PROBES,
    TRAIN,
    build,
    desired,
    learned,
    question,
    schedule,
    split,
)
from .position_search import SEEDS, variant


class PositionBinding(TestCase):
    def test_combinations_and_labels_are_balanced(self):
        for seed in SEEDS:
            test = split(seed)
            seen = learned(seed)
            self.assertEqual(len(seen), 4)
            self.assertEqual(set(seen) | set(test), set(range(6)))
            self.assertFalse(set(test) & set(seen))
            self.assertEqual(sorted(x for i in test for x in PAIRS[i]), list(range(4)))
            samples = schedule(seed, 2)
            self.assertEqual(len(samples), 96)
            self.assertEqual(set(samples), set(product(TRAIN, seen, BITS, BITS)))
            for w in BITS:
                hits = Counter((q, desired(seed, w, {}, i, r, q)) for _, i, r, q in samples)
                self.assertEqual(len(hits), 8)
                self.assertEqual(set(hits.values()), {12})

    def test_same_trials_switch_only_query_meaning(self):
        spec = variant(conditions=PROBES)
        a, b = [build(SEEDS[0], w, spec) for w in BITS]
        self.assertEqual(a["probes"], b["probes"])
        self.assertEqual(len(a["probes"]), 144 * len(PROBES) + 1)
        for q in a["probes"]:
            self.assertTrue(set(q) <= {"cue", "frames"})
        for x, y in zip(a["lessons"], b["lessons"], strict=True):
            self.assertNotEqual(x.pop("effect"), y.pop("effect"))
            self.assertEqual(x, y)
            self.assertEqual([len(x["cue"]), *[len(f["cue"]) for f in x["frames"]]], [24] * 3)
            self.assertEqual([f["at"] for f in x["frames"]], [1200, 2400])

    def test_omissions_and_question_before_letters(self):
        spec = variant()

        def q(i, k):
            return question(spec, "base", 0, 0, i, k)

        self.assertEqual(q(0, "no_question"), q(1, "no_question"))
        self.assertNotEqual(q(0, "asked"), q(1, "asked"))
        item = q(0, "asked")
        first = q(0, "first_cue")
        self.assertEqual(first["cue"], item["frames"][1]["cue"])
        self.assertEqual(first["frames"][0]["cue"], item["cue"])
        self.assertEqual(first["frames"][1]["cue"], item["frames"][0]["cue"])
        self.assertEqual(q(0, "no_first")["cue"], ())
        self.assertEqual(q(0, "no_second")["frames"], item["frames"][1:])
        self.assertEqual(q(0, "late_question")["frames"][-1]["at"], 3600)

    def test_irregular_gaps_and_masked_questions(self):
        spec = variant(prefix=2400, training="first_cue")
        a = build(29701, 0, spec)
        self.assertEqual(a["settings"]["interval"], 6200)
        self.assertTrue(all([f["at"] for f in p["frames"]] == [2400, 3600] for p in a["lessons"]))

        def q(i, k):
            return question(spec, "base", 0, 0, i, k)

        self.assertEqual(q(0, "blank_cue"), q(1, "blank_cue"))
        self.assertEqual(q(0, "blank_cue")["frames"], q(0, "first_cue")["frames"])
        self.assertEqual(q(0, "cue_second_only")["frames"], q(0, "first_cue")["frames"][1:])
        self.assertEqual(q(0, "cue_alone")["frames"], [])
        self.assertEqual([f["at"] for f in q(0, "later_cue")["frames"]], [2200, 3400])
        self.assertEqual([f["at"] for f in q(0, "early_first")["frames"]], [2200, 3600])
        with self.assertRaises(ValueError):
            build(29701, 0, variant(prefix=3800, training="first_cue"))
