"""Boundary cases for paired predictions, scoring and the factorial estimates."""

from unittest import TestCase

import numpy as np

from .coupled import ARMS, DEADLINE, contrasts, prediction, score

JOB = {"outputs": [2, 1], "senses": [list(range(16)), list(range(16, 32))]}


def trial(a=0, b=0, triggers=(2,), when=DEADLINE):
    signals = [(675 + i, 8301) for i in triggers]
    signals.extend((951 + i, when) for i in range(a))
    signals.extend((967 + i, when) for i in range(b))
    return {"spikes": signals}


class Coupled(TestCase):
    def test_vote_margin_and_deadline(self):
        for a, b, expected in [
            (3, 0, "weak"),
            (3, 4, "ambiguous"),
            (4, 4, "ambiguous"),
            (2, 4, 1),
            (4, 2, 0),
        ]:
            self.assertEqual(prediction(trial(a, b), JOB["senses"]), expected)
        self.assertEqual(prediction(trial(16, 0, when=DEADLINE + 1), JOB["senses"]), "weak")

    def test_both_worlds_must_agree_with_their_own_consequence(self):
        q = {"target": 0, "state": 1}
        valid = (trial(0, 4), trial(4))
        self.assertEqual(score(valid, q, JOB)["joint"], 1)
        for failure, flag in (
            (trial(2, 4), "wrong"),
            (trial(4, 5), "ambiguous"),
            (trial(), "weak"),
        ):
            item = score((valid[0], failure), q, JOB)
            self.assertEqual((item["motor"], item["joint"], item[flag]), (1, 0, 1))
        for actuators in ((), (2, 1), (3,)):
            pair = (trial(0, 4, actuators), trial(4, 0, actuators))
            self.assertEqual(score(pair, q, JOB)["joint"], 0)
            self.assertEqual(score(pair, q, JOB)["motor"], 0)

    def test_no_action_and_no_clear_prediction_if_target_absent(self):
        blank = trial(triggers=())
        q = {"target": None, "state": 1}
        for other, expected in ((trial(3, 0, ()), 1), (trial(0, 4, ()), 0), (trial(4, 5, ()), 1)):
            self.assertEqual(score((blank, other), q, JOB)["joint"], expected)
        self.assertEqual(score((trial(), trial()), q, JOB)["motor"], 0)

    def test_pair_and_fourth_differences_use_only_factorial_arms(self):
        samples = np.array([[0, 1], [1, 0]])
        counts = {a: np.array([3, 5]) * int(a & 12 == 12) for a in ARMS}
        counts[31] = np.array([0, 0])
        table = contrasts(counts, samples, 8)
        self.assertEqual(table["4x8"]["delta"], 0.5)
        self.assertEqual(table["1x2x4x8"]["signs"], [0, 2, 0])
        self.assertEqual(table["15-31"]["interval"], [0.5, 0.5])
        self.assertEqual(table["1x8"]["delta"], 0)
        counts[15] += np.array([2, 0])
        self.assertEqual(contrasts(counts, samples, 8)["1x2x4x8"]["delta"], 0.125)
