"""Distinguish returns of an earlier rule from any currently successful choice."""

from itertools import product
from unittest import TestCase

from . import audit_question_recall as audit
from .question_memory import request
from .question_recall import ARMS, ORDERS, designs, paired, summarize


def synthetic():
    def stage(original, second):
        def mask(bits):
            return {"correct": bits, "transfer": bits, "internal": bits}

        return {"first": mask(original), "second": mask(second)}

    data = {}
    for name in designs():
        opposite = "opposite" in name
        control = name.endswith("-control")
        first = 0b111111 if not opposite else 0b111101
        old = 0b001000 if control else (0b110001 if opposite else 0b010111)
        new = 0b001111 if opposite else 0b111111
        data[name] = {"masks": {"96": stage(first, 0), "288": stage(old, new)}}
    return data


class Recall(TestCase):
    def test_histories_change_only_the_first_ninety_six_teacher_signals(self):
        plans = designs()
        self.assertEqual(len(plans), 16)
        for arm, order, w in product(ARMS, ORDERS, range(2)):

            def make(key, a=arm, k=order, world=w):
                return request(31370, world, plans[f"{a}-{k}-{key}"])

            a, b = [make(k + "-control") for k in ("previous", "opposite")]
            self.assertEqual(a | {"retrieval": {"question": 1.3}}, make("previous-q130"))
            self.assertEqual(a | {"lessons": b["lessons"]}, b)
            self.assertEqual(a["lessons"][96:], b["lessons"][96:])
            for x, y in zip(a["lessons"][:96], b["lessons"][:96], strict=True):
                self.assertEqual(x | {"effect": y["effect"]}, y)
                self.assertNotEqual(x["effect"], y["effect"])

    def test_require_the_other_history_and_both_first_successes_at_the_same_index(self):
        block = synthetic()
        labels = paired(block, "threshold", "original")
        self.assertEqual(labels["simple"], 0b010111)
        self.assertEqual(labels["eligible"], 0b110101)
        self.assertEqual(labels["returned"], 0b010001)
        self.assertEqual(labels["lost"], 0b001000)
        self.assertEqual(labels["both"], 0b000001)
        data = {"123": block}
        result = summarize(data)
        self.assertEqual(audit.summarize(data), (result["totals"], result["counts"]))
        self.assertEqual(result["counts"]["123"]["threshold"], 4)
        self.assertEqual(result["totals"]["target-zoom2"]["correct"]["lost"], 2)
        self.assertEqual(result["totals"]["target-joint"]["correct"]["lost"], 0)
