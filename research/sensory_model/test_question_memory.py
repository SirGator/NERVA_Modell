"""Interventions touch the initial question only and keep every subsequent image unchanged."""

from itertools import combinations
from pathlib import Path
from unittest import TestCase

from sensory_organization.temporal import mask
from sensory_organization.trials import NOVEL, TRAIN, bank

from . import (
    audit_question_access,
    audit_question_rank,
    question_access,
    question_confirmation,
    question_layout,
    question_rank,
    question_rates,
    question_scale,
)
from .audit_glyph_roles import banks
from .audit_question_confirmation import SEEDS as CONFIRM
from .audit_question_confirmation import checks
from .audit_question_memory import check_design, supports, treatments
from .audit_question_rates import controls, masks
from .budget_replay import verify_series
from .cohort import records
from .question_memory import CAPS, TYPES, designs, prompts, request, variant


class Maintenance(TestCase):
    def test_only_the_disposable_copy_is_changed_for_retrieval(self):
        baseline = question_confirmation.designs()
        caps = audit_question_access.limits()
        plans = question_access.designs()
        self.assertEqual(set(plans), set(caps))
        for label, spec in plans.items():
            action = "physical-" + label.split("-")[0]
            self.assertEqual(spec, baseline[action] | {"retrieval": caps[label]})
        control = request(31300, 1, plans["source-control"])
        intervention = request(31300, 1, plans["source-q55"])
        self.assertEqual(control | {"retrieval": {"question": 0.55}}, intervention)
        with self.assertRaises(ValueError):
            verify_series({"retrieval": {"caps": {"question": 0.55}}})
        with self.assertRaises(ValueError):
            verify_series({}, retrieval={"gate": 1.0})

    def test_paired_rank_comparison_requires_first_success_and_tracks_case_turnover(self):
        self.assertEqual(list(audit_question_rank.SEEDS), question_rank.SEEDS)
        self.assertEqual(set(audit_question_rank.NAMES), set(question_rank.ARMS))
        self.assertTrue(set(question_rank.SEEDS).isdisjoint(CONFIRM))
        names = question_rank.designs()

        def cases(new):
            def sample(a, b):
                return {
                    label: {"correct": value, "internal": value, "transfer": value}
                    for label, value in zip(("first", "second"), (a, b), strict=True)
                }

            return {"masks": {"96": sample(7, 0), "192": sample(15, new), "288": sample(15, 14)}}

        data = {"1": {k: cases(9 if k.startswith("uniform-") else 11) for k in names}}
        measured = question_rank.summarize(data)
        audit_question_rank.verify({"starts": data, "means": names} | measured)
        self.assertEqual(measured["difference"], {"1": 2})
        low = measured["totals"]["low"]
        self.assertEqual(
            [low[k] for k in ("early_correct", "late_correct", "gained", "lost")], [4, 4, 2, 2]
        )
        low["lost"] = 0
        with self.assertRaises(ValueError):
            audit_question_rank.verify({"starts": data, "means": names} | measured)

    def test_rank_gains_match_across_both_regions_and_leave_the_inputs_intact(self):
        reference = question_layout.designs()
        conditions = masks()
        plans = question_rates.designs()
        self.assertEqual(len(plans), 2 * len(conditions))
        for key, spec in plans.items():
            arm, order = key.split("-")
            pattern = conditions[arm]
            config = spec["config"].copy()
            self.assertEqual(config.pop("slow"), pattern)
            slowed = sum(pattern[region].bit_count() for region in ("gate", "prediction"))
            mean_gain = 1 - (1 - pattern["scale"]) * slowed / 16
            self.assertEqual(mean_gain, 1 if arm == "unchanged" else 0.75)
            self.assertEqual(spec | {"config": config}, reference["legacy-" + order])

    def test_unit_gain_must_reproduce_the_previous_result(self):
        masks_one = masks()["unchanged"]

        def row(name, state, **settings):
            return {
                "description": {"seed": 1, "name": name + "-original"},
                "records": [{"response": {"timed_visual": settings, "state": state}}],
            }

        old = row("legacy", [1])
        trial = row("unchanged", [1], slow=masks_one)
        self.assertEqual(list(controls([trial], [old])), [trial])
        with self.assertRaises(ValueError):
            list(controls([], [old]))
        for wrong in [row("unchanged", [2], slow=masks_one), row("unchanged", [1])]:
            with self.assertRaises(ValueError):
                list(controls([wrong], [old]))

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
