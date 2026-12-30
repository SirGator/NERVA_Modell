"""Checks for the archived paired histories and the two-way motor exchange."""

from copy import deepcopy
from unittest import TestCase

from . import visual_paths as paths
from .cohort import batches, records


class MotorPathStudy(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed, cls.rows = next(batches(records(paths.ARCHIVE)))
        cls.native, cls.clustered, cls.other, _ = (r["records"]["response"] for r in cls.rows)

    def test_protocol_has_same_graph_and_field_with_three_rules(self):
        plans = paths.standard()
        self.assertEqual(len(plans), 12)
        self.assertEqual(len(paths.exchange()), 4)
        self.assertEqual(self.seed, paths.PILOT)
        for group in paths.study.GROUPS:
            pair = plans[group + "_pair"]
            self.assertTrue(pair["neuromodulation"])
            self.assertEqual(pair["rule"], "Pair")
            for mode in ("direct", "carry"):
                self.assertEqual(plans[f"{group}_{mode}"] | {"rule": "Pair"}, pair)
        for row in self.rows:
            spec = paths.exchange()[row["description"]["name"]]
            paths.check(self.seed, spec, row["records"])
            with self.assertRaisesRegex(ValueError, "request"):
                paths.check(self.seed, spec, row["records"] | {"request": "0" * 64})

    def test_reciprocal_outcomes_cover_held_ambiguous_and_new_answers(self):
        for c, t in ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2)):
            m = paths.classify(0, 1, c, t)
            self.assertEqual(m["restored"], t == 0)
            self.assertEqual(m["transferred"], c == 1)
            self.assertEqual(m["retained"], (c, t) == (0, 1))
            self.assertEqual(m["both"], (c, t) == (1, 0))
            self.assertEqual(m["third"], 2 in (c, t))
        self.assertEqual(paths.classify(1, 1, 1, 1), {"same": 1, "unmasked": 0})
        self.assertEqual(paths.classify(1, 1, 1, 0), {"same": 1, "unmasked": 1})

    def test_replay_checks_contacts_and_upstream_state(self):
        z = self.native
        d = z["interference"]["ab"]

        def audit(swap):
            return paths.validate_exchange(z["graph"]["edges"], d["none"], d["both"], swap)

        chosen = d["motor_to_control"]
        self.assertGreater(audit(chosen), 0)
        for i in [0, 3072, 4096]:
            altered = deepcopy(chosen)
            altered["weights"][i] ^= 1
            with self.assertRaisesRegex(ValueError, "donor"):
                audit(altered)
        with self.assertRaisesRegex(ValueError, "count"):
            audit(chosen | {"changed": 0})
        altered = deepcopy(chosen)
        altered["trials"][0]["core"].pop()
        with self.assertRaisesRegex(ValueError, "upstream"):
            audit(altered)
        altered = deepcopy(chosen)
        altered["trials"][-1]["core"].append([768, altered["trials"][-1]["start"]])
        with self.assertRaisesRegex(ValueError, "black"):
            audit(altered)

    def test_controlled_wiring_within_profile_and_different_choices_across_profiles(self):
        h = self.clustered
        self.assertEqual(h["initial"], self.native["initial"])
        counts = paths.recurrent_groups(h["interference"], h["graph"]["edges"])
        self.assertEqual(
            {k: len(v) for k, v in counts.items()}, {"cluster": 512, "adjacent": 256, "bridge": 256}
        )
        self.assertEqual(len({n for group in counts.values() for n in group}), 1024)
        by_path = paths.weights(h["graph"], h["interference"])
        self.assertEqual(by_path["inner"], sum(by_path[k] for k in counts))
        diff = paths.compare_profiles(self.native, self.other)
        self.assertGreater(diff["motor_different_pairs"], 0)
        self.assertEqual(diff["visual_different_pairs"], 0)
        altered = deepcopy(self.other)
        altered["initial"][0] ^= 1
        with self.assertRaisesRegex(ValueError, "visual inputs"):
            paths.compare_profiles(self.native, altered)

    def test_paired_contrast_preserves_sign_of_ties_and_reversals(self):
        self.assertEqual(
            paths.paired([1, -2, 0, 1]),
            {
                "changes": [1, -2, 0, 1],
                "total": 0,
                "median": 0.5,
                "positive_tied_negative": [2, 1, 1],
            },
        )
        examples = {}
        from collections import Counter

        for i, changes in enumerate([(0, 2, 0, 5), (2, 0, 3, 1)]):
            examples[str(i)] = {
                name: {"pair": Counter(keys_vs_frozen=value)}
                for name, value in zip(paths.study.GROUPS, changes, strict=True)
            }
        report = paths.architecture(examples)["keys_vs_frozen"]
        self.assertEqual(report["cortical"]["changes"], [2, -2])
        self.assertEqual(report["hippocampal"]["changes"], [5, -2])
        self.assertEqual(report["interaction"]["changes"], [3, 0])
