"""Run from research after building the release example coincidence."""
import json
from pathlib import Path
import tempfile
import unittest

from . import language as lang, worlds
from .engine import Inconclusive, digest, discover, recall
from .extend import extend
from .reuse import load
from .train import NUMBER_INPUTS, LIST_INPUTS, train
from .transfer import evaluate


class Experiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.memory = train()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "memory.json"
            path.write_text(json.dumps(cls.memory))
            cls.library = load(path)

    def test_transfer(self):
        for row in self.memory["quantity"]["history"]:
            self.assertLess(max(row["input"]), 4)
        extension = dict(library=digest(self.library), pipeline=extend(self.library))
        results = evaluate(self.library, extension)
        self.assertEqual(results.pop("example"), 12)
        self.assertIsNone(results.pop("empty_list"))
        for counts in results.values():
            self.assertGreater(counts["total"], 0)
            self.assertEqual(counts["correct"], counts["total"])

    def test_revisions_and_replay(self):
        self.assertEqual(train(), self.memory)
        for task in self.memory.values():
            history = task["history"]
            self.assertEqual(sum(r["phase"] == "challenge" for r in history), 8)
            self.assertTrue(any(r["predicted"] != r["observed"] and
                                r["proposed"] != r["selected"] for r in history))

    def test_incomplete_language_and_frozen_synapses(self):
        for options in (dict(frozen=True), dict(budget=1)):
            with self.assertRaises(Inconclusive):
                discover(lang.arithmetic(), NUMBER_INPUTS, lang.number, worlds.boxes, **options)
        with self.assertRaises(Inconclusive):
            discover(lang.arithmetic(False), NUMBER_INPUTS, lang.number, worlds.boxes)

    def test_memory_ablation(self):
        for removed in ("program", "quantity"):
            partial = dict(self.library)
            del partial[removed]
            with self.assertRaises(Inconclusive):
                extend(partial)
        altered = dict(self.memory["quantity"], program=0)
        with self.assertRaises(ValueError):
            recall(altered, lang.arithmetic())

    def test_other_worlds(self):
        result = discover(lang.arithmetic(), NUMBER_INPUTS, lang.number, worlds.staircase)
        self.assertEqual(lang.number(result["program"], (6, 2)), 15)
        result = discover(lang.sequences(), LIST_INPUTS, lang.sequence, min)
        self.assertEqual(lang.sequence(result["program"], (23, -8, 41)), -8)
        rules = lang.conjunctions(lang.FEATURES)
        result = discover(rules, rules, lang.applies, lambda edges: int((2, 1) in edges))
        self.assertEqual(result["program"], ((2, 1),))

    def test_missing_premises_have_countermodels(self):
        rule = self.library["relations"]
        self.assertIsNone(worlds.counterexample(rule))
        for premise in rule:
            self.assertIsNotNone(worlds.counterexample([premise]))

    def test_published_run_and_conjectures(self):
        from . import conjecture
        from .export_lean import export
        root = Path(__file__).parent / "results"
        memory, extension, laws, scores = [
            json.loads((root / (f + ".json")).read_text())
            for f in ("memory", "extension", "laws", "scores")]
        self.assertEqual(digest(memory), digest(self.memory))
        self.assertEqual(digest(extension["pipeline"]), digest(extend(self.library)))
        self.assertEqual(evaluate(self.library, extension), scores)
        statements = conjecture.conjectures(self.library["quantity"])
        self.assertEqual(digest(statements), digest(laws["equations"]))
        self.assertEqual(len(statements), 3)
        self.assertIn("def allClaims", export(self.library, extension, laws))
        with self.assertRaises(ValueError):
            export(self.library, extension, {**laws, "library": "altered"})

    def test_scaling_protocol(self):
        import csv
        from .scaling import CATALOG, COUNTS, SEEDS, WIDTHS, TRANSFER, trial
        file = Path(__file__).parent / "results/grid.csv"
        with file.open() as f:
            rows = list(csv.DictReader(f))
        regular, control = rows[:-3], rows[-3:]
        self.assertEqual(len(TRANSFER), 240)
        self.assertEqual(len(regular), len(SEEDS) * len(COUNTS) * len(WIDTHS))
        keys = set()
        for row in regular:
            keys.add((int(row["seed"]), int(row["programs"]), int(row["input_bits"])))
            self.assertEqual(int(row["neurons"]), 2 * (int(row["programs"]) + 1))
            self.assertLessEqual(int(row["out_4"]), 60)
            self.assertLessEqual(int(row["out_6"]), 148)
            if int(row["out_8"]) == 240:
                self.assertEqual(row["available"], "1")
        self.assertEqual(len(keys), len(regular))
        for copies, expected in zip((1, 2, 4), control, strict=True):
            actual = trial(CATALOG, 4, "control", copies)
            self.assertEqual({k: str(v) for k, v in actual.items()}, expected)

    def test_motion_learning_is_independent_of_keyboard_orientation(self):
        from .navigation import choose, fit, predict
        for sign in (-1, 1):
            transitions = []
            for key, direction in (("a", -sign), ("d", sign)):
                x = 3
                for _ in range(3):
                    transitions.append((x, key, x + direction))
                    x += direction
            solution = fit(transitions)
            self.assertEqual(solution["supported"], 1)
            for x in range(7):
                for goal in range(7):
                    if x == goal:
                        continue
                    key, _ = choose(solution["program"], self.library["program"], x, goal)
                    actual = x + (sign if key == "d" else -sign)
                    self.assertLess(abs(actual - goal), abs(x - goal))
                    self.assertEqual(predict(solution["program"], (x, key)), actual)
            with self.assertRaises(ValueError):
                fit(transitions + [(3, "a", 3)])
