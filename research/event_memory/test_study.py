"""Synthetic tests and regression probes for the frozen policies."""

from itertools import product
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from capability_lab.experiment import save
from corroboration.evaluate import write
from . import corpus, open_data
from .ask import build, evaluate, match, prepare
from .assessment import bound, choose, f1, joint
from .candidates import shortlist
from .compare import compare
from .course import MODES
from .groups import features, pattern
from .network import batch, words
from .pairs import pairs, replace, variants, inputs, labels
from .recall import summarize
from .trial import score, advantages, SCALE, currents, triples, metrics


class DataTests(unittest.TestCase):
    def test_strict_majority(self):
        yes = dict(isValid=True, spans=[[0, 1]])
        missing = dict(isValid=False)
        split = dict(isValid=True, spans=[[0, 1], [2, 4]])
        self.assertIsNone(corpus.majority([yes, missing]))
        self.assertIsNone(corpus.majority([yes, yes, split, missing]))
        self.assertEqual(corpus.majority([yes, yes, split]), [0, 1])

    def test_qamr_votes(self):
        self.assertEqual(open_data.answer([""] * 6 + ["0", "2:4 5", "4:4 5"]), [4, 6])
        self.assertIsNone(open_data.answer([""] * 6 + ["4 6", "2:4 6", "9:"]))
        self.assertIsNone(open_data.answer([""] * 6 + ["4 5", "2:4", "9:5"]))

    def test_exclude_repeated_sentence_even_without_training_votes(self):
        raw = dict(sentenceTokens=["Ada", "runs"], sentenceId="a", verbEntries={})
        q = dict(questionString="Who runs?", answerJudgments=[dict(isValid=True, spans=[[0, 1]])])
        test = dict(
            raw,
            sentenceTokens=["ADA", "runs"],
            verbEntries={"v": dict(verbIndex=1, questionLabels={"q": q})},
        )
        with (
            patch.object(corpus, "SIZES", {"train": (1, 0, 0), "dev": (1, 1, 1)}),
            patch.object(corpus, "source", side_effect=[[raw], [test]]),
        ):
            blocked = corpus.collect(None, "train", set())[3]
            self.assertEqual(corpus.collect(None, "dev", blocked)[0], [])

    def test_data_integrity(self):
        with TemporaryDirectory() as path:
            p = Path(path)
            write(p / "corpus.json", {"test": dict(inputs="different", spans="different")})
            save(p / "test_inputs.json.gz", [])
            save(p / "test_targets.json.gz", dict(digest="different", spans=[[1, 3]]))
            with self.assertRaises(ValueError):
                inputs(p, "test")
            with self.assertRaises(ValueError):
                labels(p, "test", "targets")

    def test_token_order(self):
        self.assertEqual(words("We're in L.A."), ["We're", "in", "L", ".", "A", "."])
        a = pattern("Who asked someone?", {"who", "someone", "?"})
        b = pattern("Someone asked who?", {"who", "someone", "?"})
        self.assertEqual(features(a, True), features(b, True))
        self.assertNotEqual(features(a), features(b))

    def test_batch_omits_metadata(self):
        x = [dict(question="Who?", tokens=["Ada"], key="secret", group="train", target=[0, 1])]
        self.assertNotIn("secret", repr(batch(x)))
        self.assertNotIn("target", repr(batch(x)))
        with self.assertRaises(ValueError):
            batch(x, [0])

    def test_ambiguous_or_empty_input(self):
        for args in [
            (" ", ["Who?"], None),
            ("A", [""], None),
            ("A", ["A " * 65], None),
            ("Ada saw Ada", ["Who?", "Whom?"], ["Ada", "saw"]),
            ("Ada left", ["Who?", "Whom?"], ["Ada", "Ada"]),
        ]:
            with self.assertRaises(ValueError):
                prepare(*args)


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.x = [
            dict(tokens=["Ada", "gave", "Tom", "one", "book"], question=q, key=str(i), group="s")
            for i, q in enumerate(("Who gave?", "To whom?", "What?"))
        ]
        self.y = [[0, 1], [2, 3], [3, 5]]
        self.p = [1, 1, 1]

    def test_bound_and_compression(self):
        self.assertEqual(bound(self.x, self.p, self.y), 1)
        self.assertEqual(bound(self.x, [0, 1, 2], self.y), 3)
        with self.assertRaises(ValueError):
            joint(self.y, self.y, [(0, 1)], [0] * 3, self.p)
        self.assertEqual(joint(self.y, self.y, [(0, 1)], [0, 1, 0], self.p)["both"], 1)

    def test_choice(self):
        stats = {k: dict(auto=dict(hit=1), given=dict(hit=30)) for k in MODES}
        self.assertEqual(choose(stats), "compact")
        stats["form"]["auto"]["hit"] = 2
        self.assertEqual(choose(stats), "form")

    def test_construct_cases(self):
        self.assertEqual(len(list(pairs(self.x, self.p, self.y))), 1)
        self.assertEqual(list(triples(self.x, self.p, self.y)), [(0, 1, 2)])
        self.assertEqual(list(triples(self.x, self.p, [[0, 2], *self.y[1:]])), [])
        self.x[2]["question"] = "WHO GAVE?"
        self.assertEqual(list(triples(self.x, self.p, self.y)), [])

    def test_names_and_positions(self):
        q = variants(self.x, self.p, self.y, [(0, 2)])
        self.assertEqual(q[0][0]["tokens"][0], q[2][0]["tokens"][3])
        self.assertEqual(q[1][-1], [3, 4])
        w, p, spans = replace(["a", "b", "c", "d", "e", "f"], 5, [0, 2], [2, 4], "id", False)
        self.assertEqual((w[p], p, spans), ("f", 3, [[0, 1], [1, 2]]))
        with self.assertRaises(ValueError):
            replace(["a", "b"], 0, [0, 1], [1, 2], "id", True)

    def test_strict_four_entry_bound(self):
        s = [[2 * SCALE, 0], [SCALE, 0]]
        self.assertEqual(match(s), dict(optima=1, order=[0, 1], radius=0.25))
        self.assertIsNone(match([[7, 1], [5, -1]])["order"])
        row = dict(ids=[0, 1], auto=dict(table=[[SCALE, 0], [0, 0]], free=False))
        self.assertEqual(metrics([row], "auto", 2)["safe_10"], 1)
        for k in (1, 5, 10):
            boundary = SCALE * 4 * k // 100
            for z in [boundary, boundary + 1]:
                row["auto"]["table"][0][0] = z
                self.assertEqual(metrics([row], "auto", 2)[f"safe_{k}"], int(z > boundary))

    def test_pairwise_does_not_imply_global(self):
        table = [[0, 1, -2], [-2, 0, 1], [1, -2, 0]]
        self.assertEqual(sorted(advantages(table)), [(-3, 3), (1, 2), (1, 2), (1, 2), (6, 3)])
        self.assertEqual(match(table)["order"], [1, 2, 0])
        r = metrics([dict(ids=[0, 1, 2], auto=dict(table=table, free=False))], "auto", 3)
        self.assertEqual((r["strict"], r["all_pairs"], r["cycle_win"]), (0, 1, 1))

    def test_exact_span_reconstruction_and_ties(self):
        self.assertEqual(currents(dict(volts=[[1, 0, 0]], span=[0, 1])), [[SCALE, 0, 0]])
        with self.assertRaises(ValueError):
            currents(dict(volts=[[0, 0, 0]] * 2, span=[1, 2]))
        with self.assertRaises(ValueError):
            currents(dict(volts=[[0.1, 0, 0]], span=[0, 1]))

    def test_top_k_matches_all_spans(self):
        rng = random.Random(20023)
        for n, k in product(range(1, 13), [1, 3, 8]):
            row = [[rng.randint(-2, 2) for _ in range(3)] for _ in range(n)]
            all_spans = sorted(
                (-score(row, (i, j)), j, i) for j in range(1, n + 1) for i in range(j)
            )
            expected = [[i, j] for _, j, i in all_spans[:k]]
            self.assertEqual(shortlist(dict(volts=row, span=expected[0]), k), expected)

    def test_metrics_and_conflicts(self):
        self.assertAlmostEqual(f1([0, 2], [1, 3]), 0.5)
        self.assertTrue(compare("A, b", "a , B")["match"])
        r = summarize([self.x[0]] * 2, self.y[:2], [[[0, 1], [2, 3]]] * 2, None)
        self.assertEqual((r["unique"], r["ceiling"], r["conflicting"]), (1, 1, 1))
        self.assertEqual(r["recall"]["single"]["3"], 2)


@unittest.skipUnless(os.getenv("NERVA_LAB") and os.getenv("NERVA_EVENTS"), "trained readers needed")
class NativeTests(unittest.TestCase):
    def reader(self, free):
        return build(Path(os.environ["NERVA_LAB"]), Path(os.environ["NERVA_EVENTS"]), free)

    def test_main_and_supplied_candidates(self):
        x, spans = prepare(
            "Mira handed Taro a key.",
            [
                "Who handed someone something?",
                "Who did someone hand something to?",
                "What did someone hand someone?",
            ],
            ["a key", "Taro", "Mira"],
        )
        model = self.reader(False)
        result = evaluate(model, x, spans, 3)
        self.assertEqual([q["answer"] for q in result["answers"]], ["Mira", "Taro", "a key"])
        self.assertEqual(result["binding"]["order"], [2, 1, 0])
        self.assertEqual([q["span"] for q in result["answers"]], [q["span"] for q in model.read(x)])
        self.assertEqual(len(result["answers"][0]["more"]), 2)

    def test_free(self):
        x, spans = prepare("Mira handed Taro a key.", ["What did Mira hand to Taro?"], None)
        r = evaluate(self.reader(True), x, spans)
        self.assertEqual(r["answers"][0]["answer"], "a key")
        self.assertNotIn("binding", r)


if __name__ == "__main__":
    unittest.main()
