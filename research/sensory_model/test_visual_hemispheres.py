"""Cross-check the live sensory experiment against a second construction of the graph."""

from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest import TestCase, skipUnless

from . import audit_visual_hemispheres as audit
from . import visual_hemispheres as study
from .__main__ import execute, setup
from .hemisphere_demo import activity, evaluate, layout
from .model import executable

BINARY = executable().with_name("visual_placement")


class SplitGraph(TestCase):
    def test_all_recipes_and_both_lesson_orders(self):
        self.assertEqual(list(audit.SEEDS), study.SEEDS)
        self.assertEqual(list(study.layouts()), list(audit.LAYOUTS))
        self.assertEqual(len(study.designs()), 28)
        for profile, key in product(study.base.PROFILE, audit.LAYOUTS):
            spec = study.designs()[profile + "_" + key]
            self.assertEqual(
                study.request(31720, spec), audit.job(31720, profile, audit.LAYOUTS[key])
            )
        self.assertEqual(layout(), study.layouts()["h4"])
        self.assertEqual(layout(native=True), None)
        self.assertEqual(layout(hemispheres=1), study.layouts()["h1"])
        self.assertEqual(layout(hemispheres=6), study.layouts()["h6"])
        self.assertEqual(layout(sizes=[64, 192]), study.layouts()["h2_small"])
        self.assertEqual(layout(clusters=4), study.layouts()["h4_clusters"])
        self.assertEqual(layout(bridges=0), study.layouts()["h4_closed"])
        args = setup().parse_args(["hemispheres", "--hemisphere-sizes", "192,64", "--layers", "4"])
        self.assertEqual(args.hemisphere_sizes, [192, 64])
        self.assertEqual(args.layers, 4)

    def test_select_delayed_publication_on_both_native_experiments(self):
        for action, default in [("hemispheres", "pair"), ("rules", "automatic")]:
            parser = setup()
            options = parser.parse_args([action])
            self.assertEqual(options.rule, default)
            self.assertFalse(options.neuromodulation)
            for flag in ("--learning-rule", "--rule"):
                select = parser.parse_args([action, flag, "three-accumulated", "--neuromodulation"])
                self.assertEqual(select.rule, "three-accumulated")
                self.assertTrue(select.neuromodulation)
        for kwargs in ({"rule": "other"}, {"neuromodulation": 1}):
            with self.assertRaises(ValueError):
                evaluate(Path(__file__), **kwargs)

    def test_invalid_cli_parameters_never_need_a_running_model(self):
        with self.assertRaisesRegex(ValueError, "sensory_model.build"):
            evaluate(Path("no-visual-program"))
        for kwargs in (
            {"native": True, "bridges": 0},
            {"native": True, "hemispheres": 1},
            {"native": 1},
            {"hemispheres": 4, "sizes": [64] * 4},
            {"layers": 4, "clusters": 4},
            {"hemispheres": True},
            {"hemispheres": 0},
            {"hemispheres": 257},
            {"hemispheres": 1, "bridges": 1},
            {"bridges": 5},
            {"bridges": -1},
            {"bridges": False},
            {"layers": 6},
            {"clusters": 32},
            {"layers": 0},
            {"sizes": [1, 255]},
            {"sizes": [1, 127]},
            {"sizes": [0, 256]},
            {"sizes": "64,192"},
            {"architecture": "both"},
            {"seed": True},
            {"seed": 2**64},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                evaluate(Path(__file__), **kwargs)

    def test_preservation_requires_both_controls_and_exact_event_times(self):
        for bits in product(range(4), repeat=4):
            values = [{(768, t) for t in (1, 2) if v & t} for v in bits]
            self.assertEqual(study.measure(*values), audit.classify(*values))
        empty = set()
        train = {(768, 1)}
        moved = {(768, 2)}
        self.assertFalse(study.measure(train, train, moved, train)["exact"])
        self.assertFalse(study.measure(empty, train, train, train)["exact"])
        self.assertEqual(study.measure(train, moved, train, moved)["repeat"], 2)
        self.assertEqual(study.measure(train, moved, train, {(768, 3)})["mixed"], 1)

    def test_paired_criteria_require_acquisition_retention_and_new_learning(self):
        def stats(exact, changed, other):
            return {
                "first_core": {"exact": exact, "changed": changed},
                "second_core": {"exact": other},
            }

        def outcome(gain, wins, changed, second):
            rows = {
                i: {
                    p + "_" + k: stats(0, 8, 8)
                    for p, k in product(study.base.PROFILE, ("h4", "h1", "h4_clusters"))
                }
                for i in range(24)
            }
            for i in range(wins):
                rows[i]["cortical_h4"] = stats(
                    gain - wins + 1 if i == 0 else 1, 8 - int(i < changed), 8 - int(i < second)
                )
            self.assertEqual(study.decision(rows), audit.decisions(rows))
            return study.decision(rows)["cortical_h4"]["passed"]

        self.assertTrue(outcome(15, 12, 8, 8))
        for args in ((14, 12, 8, 8), (15, 11, 8, 8), (15, 12, 9, 8), (15, 12, 8, 9)):
            self.assertFalse(outcome(*args))

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_all_contacts_orders_and_controls_are_checked(self):
        n = 31720
        profile = "cortical"
        recipe = audit.LAYOUTS["h4_layers"]
        job = audit.job(n, profile, recipe)
        original = study.capture(BINARY, n, study.designs()["cortical_native"])["response"]
        row = {"records": study.capture(BINARY, n, study.designs()["cortical_h4_layers"])}
        z = row["records"]["response"]
        counts = Counter()
        self.assertEqual(audit.verify(row, job, recipe, original, counts), study.outcomes(z))
        self.assertEqual(counts["histories"], 8)
        self.assertEqual(counts["images"], 104)
        parts = activity(z)
        for order, groups in parts.items():
            for arm in study.HISTORIES:
                total = sum(len(v["core"]) for v in z["interference"][order][arm]["trials"])
                self.assertEqual(total, sum(g["spikes"][arm] for g in groups))
        for k in ("local_changed", "bridge_changed"):
            self.assertEqual(
                sum(p[k] for ps in parts.values() for p in ps), study.outcomes(z)["contacts"][k]
            )
        for case in (
            "target",
            "delay",
            "initial",
            "extra",
            "frozen",
            "order",
            "time",
            "input",
            "keys",
            "negative",
            "contact",
        ):
            bad = deepcopy(row)
            v = bad["records"]["response"]
            d = v["interference"]["ba"]
            t = d["both"]["trials"][1]
            if case == "target":
                edge = next(e for e in v["graph"]["edges"] if e[1] >= 768 and e[2] < 1024)
                edge[2] = edge[1]
            elif case == "delay":
                v["graph"]["edges"][0][3] += 1
            elif case == "initial":
                v["initial"][3] += 1
            elif case == "extra":
                d["extra"] = d["first"]
            elif case == "frozen":
                d["first"]["history"][1][0][3] = 1
            elif case == "order":
                d["both"]["history"][0][0][1] += 1
            elif case == "negative":
                d["second"]["history"][1][1][2] = -1
            elif case == "contact":
                d["both"]["weights"].pop()
            elif case == "time":
                t["end"] += 1
            elif case == "input":
                t["input"] += 1
            else:
                t["keys"] = [105]
            with self.subTest(case=case), self.assertRaises(ValueError):
                audit.verify(bad, job, recipe, original, Counter())

    @skipUnless(BINARY.is_file(), "build visual_placement first")
    def test_single_start_reports_per_part_activity(self):
        v = execute(setup().parse_args(["hemispheres", "--layers", "4"]))
        self.assertEqual(v["layout"], study.layouts()["h4_layers"])
        self.assertEqual(v["counts"]["first_core"]["exact"], 1)
        self.assertEqual(
            v["counts"]["contacts"],
            {"local": 768, "bridge": 256, "local_changed": 36, "bridge_changed": 17},
        )
        self.assertEqual([p["spikes"]["both"] for p in v["parts"]["ab"]], [498, 309, 514, 344])
        self.assertEqual(v["images_per_phase"], 12)
