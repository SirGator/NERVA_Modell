from unittest import TestCase

from sensory_organization.temporal import build, mask, pack, trace
from sensory_organization.trials import targets

from .omission import joint
from .regulation import designs


class Prediction(TestCase):
    def test_only_the_selected_physical_parameter_differs(self):
        plans = designs()
        reference = plans["predict"]["config"]
        for a, b in (
            ("locked", "learn"),
            ("unpaired", "collateral"),
            ("same", "opposite"),
            ("inactive", "veto"),
            ("late", "delay"),
            ("early", "delay"),
        ):
            variant = plans[a]["config"]
            self.assertNotEqual(reference, variant)
            self.assertEqual(
                reference,
                variant | {"regulator": variant["regulator"] | {b: reference["regulator"][b]}},
            )

    def test_a_single_unwanted_spike_breaks_each_pair_with_that_sign(self):
        p = build(12, 0, designs()["predict"])["probes"]
        # Infer each desired target using the known presentation order.
        from sensory_organization.position import PAIRS

        ports = targets(12, 0)
        cells = [[0] * len(p) for _ in range(2)]
        for w in range(2):
            for i in range(72, 144):
                rev, q = divmod(i % 4, 2)
                slot = q ^ w
                label = PAIRS[i // 4 % 6][slot ^ rev]
                cells[w][i] = (1 << (608 + 8 * ports[label])) | (
                    mask(p[i]["frames"][slot]["cue"]) << 480
                )
            for i in range(192, 240):
                slot, q = divmod(i % 4, 2)
                if slot == (q ^ w):
                    cells[w][i] = (1 << (608 + 8 * ports[i // 4 % 4])) | (
                        mask(p[i]["frames"][0]["cue"]) << 480
                    )
        self.assertEqual(set(joint(12, cells, p).values()), {1})
        cells[1][192] |= 1 << 608
        after = joint(12, cells, p)
        self.assertEqual(after["full"], 15 / 18)
        self.assertEqual(after["single"], 11 / 12)
        self.assertEqual(after["exact"], 1)
        self.assertEqual(after["quiet"], 47 / 48)

    def test_extended_traces_remain_lossless_and_bounded(self):
        r = pack({"cells": 675, "tests": [{"spikes": [(674, 1), (672, 7351)]}], "training": []})
        record = r["tests"][0]
        self.assertEqual(trace(record, 675)[0], (1 << 674) | (1 << 672))
        with self.assertRaises(ValueError):
            trace(record, 640)
