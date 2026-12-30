"""Check balanced physical source counts, crossed selection and per-source bounds."""

from itertools import product
from unittest import TestCase

from sensory_organization.visual_routes import questions, routes

from .retention import verify_caps


class Routing(TestCase):
    def test_splitting_question_inputs_does_not_redirect_a_single_motor_contact(self):
        base = {"routing": "segregated", "reverse": True}
        self.assertIsNone(questions(7, base))
        for mode, rev, cross in product(
            ("mixed", "blocks", "interleaved", "segregated"), range(2), range(2)
        ):
            cfg = base | {
                "questions": {"routing": mode, "reverse": bool(rev), "opposite": bool(cross)}
            }
            a, b = questions(7, cfg)
            self.assertEqual(routes(7, cfg), routes(7, base))
            for u, v in zip(a, b, strict=True):
                self.assertEqual(sum(u), 16)
                self.assertEqual(sum(v), 16)
                self.assertTrue(all(x != y for x, y in zip(u[::2], u[1::2], strict=True)))
                self.assertEqual(tuple(x != bool(cross) for x in u), v)

    def test_question_cap_includes_the_prediction_weights_from_the_same_field(self):
        routes = {"questions": {"routing": "segregated", "reverse": False, "opposite": True}}
        patterns = questions(4, routes)
        w = [[0.0001] * 4096 for _ in range(3)]
        w[0][0] = 0.5
        w[2][0] = 0.5
        verify_caps(w, {"question": 0.65}, questions=patterns)
        with self.assertRaises(ValueError):
            verify_caps(w, {"question": 0.65})
        w[2][0], w[2][128] = w[2][128], w[2][0]
        with self.assertRaises(ValueError):
            verify_caps(w, {"question": 0.65}, questions=patterns)
