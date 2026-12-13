import unittest
from string import ascii_lowercase

import numpy as np

from . import contact_hysteresis as h


class ContactHysteresisTest(unittest.TestCase):
    def test_all_reachable_single_contact_transitions(self):
        for weight, prior in ((0,False), (1,False), (1,True), (2,True), (3,True), (4,True)):
            for copied in (0, 1, None):
                for present in (False, True):
                    model = h.Hysteresis(2)
                    model.w[0,7], model.on[0,7] = weight, prior
                    model.step([7] if present else [], copied)
                    w = weight
                    if copied == 0:
                        w = min(4, w+1) if present else max(0, w-1)
                    self.assertEqual(model.w[0,7], w)
                    self.assertEqual(model.on[0,7], prior if w == 1 else w > 1)

    def test_different_histories_at_weight_one_survive_idle_windows(self):
        model = h.Hysteresis(2)
        for fields in ([5], [5], [3]):
            model.step(fields, 0)
        self.assertEqual(model.w[0,[3,5]].tolist(), [1,1])
        self.assertEqual(model.on[0,[3,5]].tolist(), [False,True])
        for _ in range(10):
            model.step([3], None)
            model.step([3], 1)
        self.assertEqual(model.w[0,[3,5]].tolist(), [1,1])
        self.assertEqual(model.on[0,[3,5]].tolist(), [False,True])
        model.step([3], 0)
        self.assertEqual(model.on[0,[3,5]].tolist(), [True,False])

    def test_shared_fields_and_disagreement(self):
        a, b = list(range(64)), list(range(32,96))
        record = h.pair(a, b)
        self.assertEqual(record["A"]["hysteresis"][0], 64-16*64)
        self.assertEqual(record["A"]["base"][0], 64)
        self.assertEqual(record["AAB"]["hysteresis"], [64,64-16*64])
        self.assertEqual(record["AABB"]["hysteresis"], [64-16*64,64])
        self.assertEqual(record["ABAB"]["hysteresis"], [64-16*32]*2)
        self.assertEqual(record["AABABA"]["hysteresis"], record["AA"]["base"])
        ref = h.positive.reversal(a, b, 0)
        for rule in ref:
            self.assertEqual(ref[rule], [record["AA"+"B"*i][rule] for i in range(5)])

    def test_endpoint_includes_all_ports_and_keeps_copies(self):
        examples = {key:list(range(i*10, i*10+8)) for i, key in enumerate(ascii_lowercase)}
        actual = h.damped_contacts.DampedPathway()
        reinforced, switch = h.positive.Positive(), h.Hysteresis()
        for letter, fields in (("r", []), ("l", examples["l"]), ("l", examples["l"]),
                               ("s", examples["s"]), ("p", examples["l"])):
            i = h.k.PORTS.index(letter)
            actual.model.advance(fields, i)
            reinforced.step(fields, i)
            switch.step(fields, i)
        saved = actual.snapshot(examples)
        before = switch.w.copy()
        result = h.endpoint(actual, reinforced, switch, examples, saved)
        np.testing.assert_array_equal(switch.w, before)
        self.assertEqual(result["copies"], {"r":1,"l":2,"s":1,"p":1})
        self.assertEqual(result["outcomes"]["base"]["correct"], ["s"])
        self.assertEqual(result["outcomes"]["hysteresis"]["correct"], ["l"])
        self.assertEqual(result["comparison"]["hysteresis"]["lost"], ["s"])
        self.assertEqual(result["outcomes"]["hysteresis"]["focus"]["s"], [])
        self.assertEqual(len(result["outcomes"]["positive"]["letters"]), 26)
        saved["letters"]["z"]["drive"] += 1
        with self.assertRaises(ValueError):
            h.endpoint(actual, reinforced, switch, examples, saved)

    def test_pair_counts_and_single_exposure_denominator(self):
        examples = {key:list(range(8*i, 8*i+8)) for i,key in enumerate(ascii_lowercase)}
        ref = h.positive.series(examples, 0)["records"]
        answer = h.paired(examples, ref)
        self.assertEqual(answer["single"]["base"]["hits"], 26)
        self.assertEqual(answer["single"]["hysteresis"]["hits"], 0)
        self.assertEqual(answer["totals"]["AAB"]["hysteresis"]["only_a"], 650)
        self.assertEqual(answer["totals"]["AABB"]["hysteresis"]["only_b"], 650)
        self.assertEqual(answer["totals"]["ABAB"]["hysteresis"]["neither"], 650)
        self.assertEqual(answer["totals"]["AABABA"]["hysteresis"]["only_a"], 650)


if __name__ == "__main__":
    unittest.main()
