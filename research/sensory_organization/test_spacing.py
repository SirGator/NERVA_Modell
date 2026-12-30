from itertools import product
from unittest import TestCase

from .spacing import build, designs, order, standard


class Spacing(TestCase):
    def test_every_lesson_keeps_its_order_within_the_original_stream(self):
        for spec in designs().values():
            positions = order(spec["width"], spec["first"])
            self.assertEqual([i for i in positions if i < 36], list(range(36)))
            self.assertEqual([i for i in positions if i >= 36], list(range(36, 48)))
            for w in range(4):
                base = standard(30100, w, spec)
                study = build(30100, w, spec)
                self.assertEqual(study["lessons"][:72], base["lessons"][:72])
                self.assertEqual(
                    study["lessons"][72:], [base["lessons"][72 + i] for i in positions]
                )
                self.assertEqual(study["probes"], base["probes"])
                self.assertEqual(study["at"][-1], len(study["lessons"]))
        for width, first in product((0, 5, 8, 13), ("a", "b")):
            with self.assertRaises(ValueError):
                order(width, first)
