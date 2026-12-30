"""Equal exercises across intervals and strict ordering of each question stream."""

from collections import Counter
from unittest import TestCase

from sensory_organization.trials import digest

from .audit_question_spacing import BLOCKS, shuffled
from .practice_order import weave
from .question_memory import request
from .question_spacing import designs


class Spacing(TestCase):
    def test_spacing_preserves_the_two_orders_including_the_block_ends(self):
        old = list("abcdef")
        new = list("ABCDEF")
        self.assertEqual("".join(weave(old, new, 2)), "ABabCDcdEFef")
        self.assertEqual("".join(weave(old, new, -3)), "abcABCdefDEF")
        self.assertEqual(weave(old, new, 6), new + old)
        self.assertEqual(weave(old, new, -6), old + new)
        for v in (0, 4, 0.5, True, None):
            with self.assertRaises(ValueError):
                weave(old, new, v)
        with self.assertRaises(ValueError):
            weave(old[:-1], new, 1)
        with self.assertRaises(ValueError):
            weave([], [], 2)

    def test_schedule_does_not_change_feedback_or_example_counts(self):
        for label in ("source-original-", "reverse-flip-"):
            seed = 31300
            runs = {k: request(seed, 1, designs()[label + k]) for k in BLOCKS}
            original = runs["new96"]
            full = original["lessons"]
            self.assertEqual(full[:288], runs["short"]["lessons"])
            self.assertEqual(full[:288], runs["long"]["lessons"][:288])
            expected = Counter(map(digest, full))
            for k, v in runs.items():
                self.assertEqual(v | {"lessons": full}, original)
                if k in ("short", "long"):
                    continue
                lessons = v["lessons"]
                self.assertEqual(lessons[:192], full[:192])
                self.assertEqual(Counter(map(digest, lessons)), expected)
                expected_order = [new for new, _ in shuffled(k, seed)]
                a, b = [{tuple(row["cue"]) for row in full[i : i + 96]} for i in [0, 96]]
                self.assertFalse(a & b)
                self.assertEqual([tuple(row["cue"]) in b for row in lessons], expected_order)
