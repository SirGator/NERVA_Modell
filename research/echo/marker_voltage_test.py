import math
import unittest

from . import marker_voltage as voltage
from .field_audit import EXTRA


class VoltageTest(unittest.TestCase):
    def test_arrival_and_layout(self):
        edges = {(7,0):1.,(EXTRA,1):1.}
        # Early direct, late indirect, and an effect long after readout.
        row = dict(i=1,arm="P",phase="lesson",cue="x ",feedback=dict(text="q"),example="a",
                   sent="a",net=dict(start=21,spikes=[[21,7],[631,EXTRA],[8021,7]],drive=[0.,1.]))
        from .lesson_audit import potential
        row["net"]["drive"][0] = potential({31:[1.]},641)
        data = voltage.contributions(row,edges,"da")
        self.assertAlmostEqual(data["contrast"]["marker"],math.exp(-610/300))
        self.assertEqual(data["contrast"]["cue"],0)
        self.assertEqual(data["contrast"]["example"],-1.)
        self.assertAlmostEqual(data["margin"],math.exp(-610/300)-1.)
        opposite = voltage.contributions(dict(row,sent="d"),edges,"ad")
        self.assertEqual(opposite["margin"],-data["margin"])
        row["net"]["drive"][1] = 0.
        with self.assertRaises(ValueError):
            voltage.contributions(row,edges,"da")
