import itertools
import unittest

import numpy as np
from . import contact_response as app
from .dendrite import Dendrites


class ContactResponse(unittest.TestCase):
    def test_saturation_before_summation(self):
        c, y = np.array([3, -2, 0, 7]), np.array([-4, -2, 8, 0])
        contributions = app.responses(c, y)
        self.assertEqual({name:x.tolist() for name, x in contributions.items()}, dict(
            CY=[-12, 4, 0, 0], signCY=[-4, 2, 0, 0],
            CsignY=[-3, 2, 0, 0], signCsignY=[-1, 1, 0, 0]))

    def test_all_currents_and_history(self):
        d = Dendrites()
        x, z = np.arange(4096)%256, np.arange(29)
        d.advance(x, z, True)
        d.advance(x//2, 2*z, True)
        observed = d.advance(x, z, False)
        app.validate_current(d, x, observed)
        with self.assertRaisesRegex(ValueError, "observations"):
            app.validate_current(d, x, dict(observed, n=1))
        observed["current"][-1] += 1  # neither w nor x
        with self.assertRaisesRegex(ValueError, "current"):
            app.validate_current(d, x, observed)

    def test_zero_and_quartets(self):
        v = np.tile([0, -1], (2, 4))
        v[1, 1] = v[1, 5] = 0
        data = app.score(v)
        self.assertEqual((data["correct"], data["zeros"], data["quartets"]), (14, 10, 2))
        self.assertEqual(data["words"]["Please"]["by_cue"], [4, 3])
        self.assertEqual(data["words"]["Kindly"]["quartets"], 1)

    def test_same_distance_mask_for_both_axes_and_cues(self):
        rng = np.random.default_rng(173)
        blocks = rng.integers(-4, 5, (2, 8, 2, 8))
        data = app.subsets(blocks)
        expected = dict.fromkeys(data, 0)
        for size in range(1, 9):
            for mask in itertools.combinations(range(8), size):
                v = sum(blocks[:, :, 0, j]+blocks[:, :, 1, j] for j in mask)
                hits = (v[:, ::2] >= 0) & (v[:, 1::2] < 0)
                expected["masks"] += 1
                expected["pair40_41"] += int(hits[:, -1].all())
                expected["ordered_both"] += int((v[:, 6] > v[:, 7]).all())
                expected["common_threshold"] += int(min(v[:, 6]) > max(v[:, 7]))
                expected["please"] += int(hits[:, :2].all())
                expected["kindly"] += int(hits[:, 2:].all())
                expected["all_eight"] += int(hits.all())
        self.assertEqual(data, expected)
        self.assertEqual(data["masks"], 255)
        self.assertLess(data["pair40_41"], data["common_threshold"])
        self.assertLess(data["common_threshold"], data["ordered_both"])

    def test_vertical_pair_at_edge(self):
        base = np.full((100, 8), 153, dtype=np.int16)
        changed = base.copy()
        changed[96, 7] = 71
        result = app.edge(changed, base, Dendrites())
        self.assertEqual(result["lower"], dict(count=2, xyxy=[6, 0, 7, 0]))
        self.assertEqual(result["upper"]["count"], 0)
        self.assertEqual(result["cases"]["upper40"], result["cases"]["41"])
        self.assertEqual(result["cases"]["lower40"], result["cases"]["40"])
        self.assertGreater(result["cases"]["40"]["changed_bins"], 0)
