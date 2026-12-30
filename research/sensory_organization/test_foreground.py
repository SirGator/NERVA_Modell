from collections import Counter
from unittest import TestCase

from .audit_foreground import compact, contrast, exposure
from .foreground import KEYS, VIEWS, active, compress, job, raw, setting
from .signed_onset import condition
from .signed_onset import job as signed
from .trials import bank
from .triples import SUBSETS, designs, held_out


class Foreground(TestCase):
    def test_all_three_exposure_groups_hold_out_six_other_letters(self):
        counts = Counter()
        self.assertEqual(len(SUBSETS), 84)
        for config in designs().values():
            excluded = set(config["letters"])
            tested = held_out(config)
            self.assertEqual(len(excluded), 3)
            self.assertFalse(excluded.intersection(tested))
            self.assertEqual(len(tested), 6)
            counts.update(tested)
        self.assertEqual(set(counts.values()), {112})
        with self.assertRaises(ValueError):
            held_out({"letters": "hhh"})

    def test_signed_contrast_reproduces_both_archived_transducers(self):
        for source in ("still", "stimuli"):
            for v in VIEWS:
                for k in KEYS:
                    ids = [
                        (p + 1) * (1 if c[0] > 0 else -1)
                        for p, c in raw(source)[v, k]
                        if abs(c[0]) >= 48
                    ]
                    self.assertEqual(tuple(compact(ids, 1280)), bank(source)[v, k])
        self.assertEqual(contrast()["bold"], 380)
        self.assertNotEqual(compact([1], 1280), compact([-1], 1280))

    def test_exposure_never_contains_labels_or_test_letters(self):
        with self.assertRaises(ValueError):
            job(0, setting("hi"))
        with self.assertRaises(ValueError):
            signed(0, condition("hw"))
        for mode in ("moving", "still", "before", "after", "mixed"):
            spec = condition(meaning=mode)
            req = signed(2, spec)
            self.assertEqual(set(req), {"height", "width", "settings", "exposure", "tests"})
            self.assertEqual(len(req["tests"]), 20)
            self.assertEqual(req["exposure"], [raw(src)[VIEWS[2], q] for src, q in exposure(spec)])
            self.assertEqual(req["tests"][9], [])
            self.assertEqual(req["tests"][19], [])

    def test_reversible_address_record_and_refractory_guard(self):
        data = {"cells": 10, "exposure": [], "tests": [{"spikes": [[0, 1], [9, 301], [5, 1]]}]}
        trace = compress(data)["tests"][0]
        self.assertEqual(active(trace), 1 + 2**5 + 2**9)
        self.assertEqual(trace["events"], [[1, "21"], [301, "200"]])
        trace["events"].append([501, "20"])
        with self.assertRaises(ValueError):
            active(trace)
        for spikes in ([[0, 0]], [[1, 1], [1, 1]], [[3, 12]]):
            with self.assertRaises(ValueError):
                compress({"cells": 3, "tests": [{"spikes": spikes}], "exposure": []})
