"""Interventions touch the initial question only and keep every subsequent image unchanged."""

from itertools import combinations
from pathlib import Path
from unittest import TestCase

from sensory_organization.temporal import mask
from sensory_organization.trials import NOVEL, TRAIN, bank

from . import question_confirmation, question_layout, question_scale
from .audit_glyph_roles import banks
from .audit_question_confirmation import SEEDS as CONFIRM
from .audit_question_confirmation import checks
from .audit_question_memory import check_design, supports, treatments
from .cohort import records
from .question_memory import CAPS, TYPES, designs, prompts, request, variant


class Maintenance(TestCase):
    def test_only_the_second_query_flips_and_local_addresses_replay_the_pilot(self):
        seed = 31300
        layout = question_layout.designs()
        old = question_scale.designs()["physical-large-both"]
        for w in (0, 1):
            self.assertEqual(request(seed, w, layout["legacy-original"]), request(seed, w, old))
            for name in ("legacy", "broad", "focal", "paired", "single"):
                first, second = (
                    request(seed, w, layout[name + "-" + order]) for order in ["original", "flip"]
                )
                self.assertEqual(first["lessons"][:96], second["lessons"][:96])
                self.assertEqual(first["probes"][:156], second["probes"][:156])
                for i in range(156, 312):
                    a, b = first["probes"][i], second["probes"][i]
                    self.assertEqual(a["frames"], b["frames"])
                    self.assertEqual(a["cue"], second["probes"][i ^ 1]["cue"])
                    self.assertNotEqual(a["cue"], b["cue"])
                for a, b in zip(first["lessons"][96:], second["lessons"][96:], strict=True):
                    self.assertEqual(a | {"cue": b["cue"]}, b)
                    self.assertNotEqual(a["cue"], b["cue"])

    def test_registered_source_and_target_treatments_match_in_every_other_setting(self):
        self.assertEqual(list(CONFIRM), question_confirmation.SEEDS)
        plans = question_confirmation.designs()
        verify = checks()
        self.assertEqual(set(plans), set(verify))
        for key, spec in plans.items():
            verify[key](spec)
        for k in TYPES:
            a, b = (plans[k + "-" + p] for p in ("source", "target"))
            self.assertEqual(a["config"] | {"maintenance": b["config"]["maintenance"]}, b["config"])
            with self.assertRaises(ValueError):
                verify[k + "-source"](b)
            with self.assertRaises(ValueError):
                verify[k + "-target"](a)
        with self.assertRaises(ValueError):
            verify["physical-initial"](plans["physical-total"])

    def test_configs_and_absolute_capacity(self):
        for grid, scale in [(designs(), False), (question_scale.designs(), True)]:
            self.assertEqual(set(grid), treatments(scale))
            for k, v in grid.items():
                check_design(k, v, scale)
        self.assertAlmostEqual(128 * CAPS["equal"], 32 * (1.075 + 1.0))
        with self.assertRaises(ValueError):
            prompts(1, "bad")

    def test_only_training_inputs_choose_the_disjoint_permutation(self):
        source = Path(__file__).parent / "results/glyph-field.jsonl.xz"
        images = banks(records(source))["adklotv", "legacy"]
        old = bank("still")
        for n in range(31300, 31303):
            for name in TYPES:
                m, a, b = prompts(n, name)
                expected, x, y = supports(n, name, images)
                self.assertEqual((a, b), (x, y))
                self.assertEqual({mask(k): mask(v) for k, v in m.items()}, expected)
                self.assertEqual(len(a), 62)
                self.assertEqual(len(b), 62 if name == "same" else 58)
                if name == "separate":
                    self.assertTrue(a.isdisjoint(b))
                    self.assertTrue(set().union(*(set(old[v, k]) for v in NOVEL for k in "wg")) & b)
                if name == "same":
                    self.assertTrue(all(k == v for k, v in m.items()))
                if name != "same":
                    for (v, k), (t, h) in combinations(
                        ((v, k) for k in "wg" for v in TRAIN + NOVEL), 2
                    ):
                        expected_overlap = (images[v, k] & images[t, h]).bit_count()
                        self.assertEqual(
                            len(set(m[old[v, k]]) & set(m[old[t, h]])), expected_overlap
                        )

    def test_same_sensory_training_and_teaching_except_for_the_second_cue(self):
        for w in (0, 1):
            original = request(31300, w, variant("same", None))
            for kind in TYPES:
                other = request(31300, w, variant(kind, 0.51875))
                self.assertEqual(original["lessons"][:96], other["lessons"][:96])
                self.assertEqual(len(other["probes"]), 313)
                for k in ("lessons", "probes"):
                    for a, b in zip(original[k], other[k], strict=True):
                        self.assertEqual(a | {"cue": b["cue"]}, b)
            self.assertEqual(original["probes"][:156], original["probes"][156:312])
