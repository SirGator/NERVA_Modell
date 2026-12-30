from unittest import TestCase

from .integrated import cases, designs, fields, panel, request, variants
from .signed_onset import SOURCES
from .trials import NOVEL, bank


class Integrated(TestCase):
    def test_variant_deduplication_preserves_actual_stimuli(self):
        probes, locations = panel()
        self.assertEqual(len(probes), 698)
        self.assertEqual(len(locations), len(variants()))
        self.assertEqual(probes[-1], {"cue": ()})
        for i in locations.values():
            self.assertEqual(len(i), len(list(cases())))
        self.assertEqual({j for ptr in locations.values() for j in ptr}, set(range(697)))
        for state in range(8):
            self.assertEqual(locations["both_" + format(state, "03b")], locations["fixed_000"])
        self.assertNotEqual(locations["fixed_000"], locations["fixed_111"])

    def test_only_measured_receptors_enter_the_two_worlds(self):
        f = fields()
        for v in NOVEL:
            for k in "imcxwg":
                for src in SOURCES:
                    channel = str(int(src == "stimuli"))
                    self.assertEqual(f["fixed", v, k, channel], bank(src)[v, k])
                    self.assertEqual(f["both", v, k, channel], bank("still")[v, k])
        for setting in designs().values():
            a, b = (request(30500, w, setting) for w in (0, 1))
            self.assertEqual(a["probes"], b["probes"])
            self.assertEqual(len(a["lessons"]), 96)
            self.assertTrue(all(set(p) == {"cue", "frames"} for p in a["probes"][:-1]))
