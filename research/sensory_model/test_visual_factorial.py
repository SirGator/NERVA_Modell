"""Permutations, observational equivalence, interactions and masked differences."""

from collections import Counter
from itertools import product
from unittest import TestCase

from . import visual_factorial as study


class FactorialTest(TestCase):
    def test_selection_of_starts_and_graphs(self):
        self.assertEqual(study.SEEDS, [*range(31900, 31924), *range(32200, 32212)])
        self.assertEqual(set(study.designs()), set(study.paths.exchange()))
        for spec in study.designs().values():
            self.assertEqual(spec["rule"], "Pair")
            self.assertTrue(spec["interference"]["swap_motor"])
            self.assertTrue(spec["interference"]["swap_paths"])

    def test_weight_donors_in_each_direction_have_complementary_codes(self):
        order = {"none": "none", "both": "both"}
        for mask in range(1, 8):
            for target in study.TARGETS:
                name = study.label(mask, target)
                order[name] = name
        assignments = study.origins(order)
        self.assertEqual(len(set(assignments.values())), 16)
        self.assertEqual(
            [assignments[i] for i in range(16)],
            [
                "none",
                "visual_to_control",
                "inner_to_control",
                "visual_inner_to_control",
                "motor_to_control",
                "visual_motor_to_control",
                "inner_motor_to_control",
                "visual_inner_motor_to_control",
                "visual_inner_motor_to_trained",
                "inner_motor_to_trained",
                "visual_motor_to_trained",
                "motor_to_trained",
                "visual_inner_to_trained",
                "inner_to_trained",
                "visual_to_trained",
                "both",
            ],
        )

    def test_all_binary_readouts(self):
        # 2 constant functions, 4 possible single factors with 2 labelings.
        # Half of the 65,536 tables differ at the two original histories.
        totals = Counter()
        for sequence in product((False, True), repeat=16):
            totals.update(study.classify(sequence))
        for name in study.FACTORS:
            self.assertEqual(totals["only_" + name], 2)
            # Independence from a fixed factor leaves one 8-entry table.
            self.assertEqual(totals["active_" + name], 65536 - 256)
        self.assertEqual(totals["different"], 32768)
        self.assertEqual(totals["multiple"], 32768 - 8)
        self.assertEqual(totals["unmasked"], 32768 - 2)
        self.assertEqual(totals["third"], 0)

    def test_third_answer_rejects_apparent_motor_only_effect(self):
        panels = [frozenset({1 if i & 4 else 0}) for i in range(16)]
        self.assertEqual(study.classify(panels)["only_motor"], 1)
        panels[1] = frozenset({4})
        result = study.classify(panels)
        self.assertEqual(result["only_motor"], 0)
        self.assertEqual(result["multiple"], 1)
        self.assertEqual(result["third"], 1)
        with self.assertRaises(ValueError):
            study.classify(panels[:-1])

    def test_mixed_context_detects_motor_feedback(self):
        # Two units for three edges suffice for this isolated audit.
        edges = [[0, 0, 768], [1, 768, 769], [2, 769, 1024]]
        sample = {"input": 0, "core": [], "motor": [], "keys": [], "start": 7500001, "end": 7550000}

        def arm(mask, changed):
            return {
                "weights": [int(bool(mask & k)) for k in (1, 2, 4)],
                "trials": [dict(sample) for _ in range(13)],
                "changed": changed,
            }

        order = {"none": arm(0, 0), "both": arm(7, 0)}
        for mask in range(1, 8):
            order[study.label(mask, "control")] = arm(mask, mask.bit_count())
            order[study.label(mask, "trained")] = arm(mask ^ 7, mask.bit_count())
        graph = {"edges": edges}
        self.assertEqual(len(list(study.trials(graph, order))), 12)
        order["visual_motor_to_control"]["trials"][1]["core"] = [[768, 7500010]]
        with self.assertRaisesRegex(ValueError, "mixed state"):
            list(study.trials(graph, order))

    def test_an_eligible_image_in_one_wiring_may_not_be_eligible_in_the_other(self):
        def model(active):
            def history(order, arm):
                return {
                    "trials": [
                        {
                            "core": [[768, 4]]
                            if arm in ("first", "both") and (order, i) in active
                            else []
                        }
                        for i in range(13)
                    ]
                }

            return {
                "interference": {
                    order: {arm: history(order, arm) for arm in ("none", "first", "second", "both")}
                    for order in ("ab", "ba")
                }
            }

        a = model({("ab", 0), ("ab", 1), ("ba", 0)})
        b = model({("ab", 1), ("ba", 2), ("ab", 2)})
        # ab/2 and ba/0 are second-block pictures and must not contribute.
        result = study.paired_memory(a, b)
        self.assertEqual(result["probes"], 12)
        self.assertEqual(result["exact_native"], 2)
        self.assertEqual(result["exact_h4"], 2)
        self.assertEqual(result["common"], 1)
        self.assertEqual(result["both"], 1)

    def test_one_modifier_can_hide_competition_or_missing_motor_events(self):
        def trial(events):
            return {"keys": study.visual.keys(events), "motor": events}

        modifier = [(70, 4)]
        tied = trial(modifier + [(2, 5), (3, 5)])
        self.assertEqual(tied["keys"], [70])
        lost = study.ordinary_readout(trial(modifier + [(2, 5)]), tied)
        self.assertEqual(lost["lost"], 1)
        self.assertEqual(lost["trained_tied"], 1)
        gained = study.ordinary_readout(trial(modifier), trial(modifier + [(2, 5), (3, 4)]))
        self.assertEqual(gained["gained"], 1)
        self.assertEqual(gained["control_tied"], 0)
        self.assertEqual(gained["control_silent"], 1)
        switched = study.ordinary_readout(trial([(2, 5)]), trial([(3, 5)]))
        self.assertEqual(switched["switched"], 1)

    def test_initial_wiring_and_training_can_have_opposite_effects(self):
        def model(a, b):
            group = {
                arm: {"trials": [{"keys": values}, {"keys": []}]}
                for arm, values in (("none", a), ("both", b))
            }
            return {"interference": {"ab": group, "ba": group}}

        # Initially only a modifier differs. After training the ordinary key
        # differs while the modifier no longer does.
        report = study.paired_wiring(model([70, 1], [1]), model([1], [2]))
        self.assertEqual(report["full_frozen"], 2)
        self.assertEqual(report["ordinary_frozen"], 0)
        self.assertEqual(report["full_trained"], 2)
        self.assertEqual(report["full_diverged"], 0)
        self.assertEqual(report["ordinary_diverged"], 2)
        self.assertEqual(report["full_changed_native"], 2)
        self.assertEqual(report["ordinary_changed_native"], 0)
        self.assertEqual(report["ordinary_changed_h4"], 2)

    def test_archived_cancellation_at_the_same_image(self):
        row = next(
            r
            for r in study.records(study.ARCHIVE)
            if r["description"]["seed"] == 31901
            and r["description"]["name"] == "cortical_native_pair"
        )
        model = row["records"]["response"]
        position = study.verify.INDICES.index(40)
        branches = study.origins(model["interference"]["ab"])
        for mask, arm in branches.items():
            probe = arm["trials"][position]
            normal = set(probe["keys"]) - study.visual.MODIFIERS
            self.assertEqual(normal, set() if (mask & 3) == 1 else {56})
        trial = branches[1]["trials"][position]
        for channel in (39, 56):
            times = [t for k, t in trial["motor"] if k == channel]
            self.assertEqual(len(times), 4)
            self.assertEqual(min(times) - trial["start"], 9669)
