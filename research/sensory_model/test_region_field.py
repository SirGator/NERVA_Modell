"""Check geometry reconstruction against archived cell positions, contact labels and exact counts."""

from itertools import combinations
from statistics import median
from unittest import TestCase

from sensory_organization.trials import read

from . import region_field as field
from . import region_geometry as geometry
from .cohort import records


class RegionField(TestCase):
    def test_exact_native_sites(self):
        sites = field.positions(32000)
        expected = next(records(geometry.ARCHIVE))["records"]["initial"]["cells"]
        self.assertEqual(len(sites), 256)
        self.assertEqual(sum(inh for _, inh in sites), 51)
        self.assertEqual(sites, [(tuple(e["position"]), e["inhibitory"]) for e in expected])

    def test_field_normalization_and_symmetry(self):
        for x in (-1, -0.37, -0.25, 0, 0.13, 0.36, 1):
            v = field.mixture(x)
            self.assertAlmostEqual(sum(v), 1, places=6)
            for a, b in zip(v, reversed(field.mixture(-x)), strict=True):
                self.assertAlmostEqual(a, b, places=5)
        self.assertGreater(field.mixture(-0.37)[0], 0.85)
        self.assertGreater(field.mixture(0.37)[3], 0.85)

    def test_missing_partner_by_enumeration(self):
        for d in range(9):
            for m in range(1, 9):
                draws = list(combinations(range(8), m))
                prob = sum(min(sample) >= d for sample in draws) / len(draws)
                self.assertEqual(geometry.missing_probability(9, d, m), prob)
        for args in [(9, 0, 9), (3, 3, 2), (4, 1, 0)]:
            with self.assertRaises(ValueError):
                geometry.missing_probability(*args)

    def test_distinct_areas_and_targets(self):
        data = read(field.RESULT)
        self.assertEqual(data["controls"], {"positions": 6144, "release_contacts": 3744})
        self.assertEqual(len(data["starts"]), 24)
        for s in data["starts"].values():
            self.assertEqual(len(s), 28)
            self.assertEqual(s["cortical_native"]["far"], 0)
            self.assertEqual(s["hippocampal_native"]["far"], 0)
            self.assertEqual(s["hippocampal_h4_closed"]["between"], 0)
            for profile in ("cortical_", "hippocampal_"):
                for k in ("h4", "h4_clusters", "h4_layers", "h4_half", "h4_closed"):
                    self.assertEqual(s[profile + k]["deviation"], s[profile + "h4"]["deviation"])
                    self.assertGreater(s[profile + k]["margin"], 0.001)
                    if profile == "cortical_":
                        self.assertEqual(s[profile + k]["release"], 0)

    def test_observed_exclusions_and_negative_controls(self):
        values = list(read(geometry.ESTIMATES).values())
        self.assertEqual(len(values), 24)
        self.assertEqual(median(v["h16"]["no_candidate"] for v in values), 66.5)
        for v in values:
            self.assertEqual(v["native"]["outside"], 0)
            self.assertEqual(v["fixed_h4_clusters"]["lost_without_candidate"], 0)
            for name in ("h4_clusters", "h4_layers", "fixed_h4_clusters"):
                self.assertEqual(v["h4"]["no_candidate"], v[name]["no_candidate"])
                self.assertEqual(v["h4"]["bridges_outside"], v[name]["bridges_outside"])
            for k in ("h2", "h3", "h4", "h6", "h8", "h16"):
                s = v[k]
                self.assertLessEqual(s["lost_without_candidate"], s["no_candidate"])
                self.assertLessEqual(s["lost_without_candidate"], s["lost_bridges_outside"])
                self.assertLessEqual(s["lost_without_candidate"], s["without_next"])
