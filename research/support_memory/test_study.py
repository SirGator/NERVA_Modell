"""Cross-domain supervision, fixed budgets, labels and live NERVA integration."""

from itertools import product, combinations
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from capability_lab.choice import call
from revision_memory.ask import prepare
from .ask import batch
from .corpus import clean_review, mask, identity, references, clipped
from .release import top, score, threshold, accept
from .assessment import points, summary, sentence_rank
from .learning import outcomes
from .cues import views
from .specialist import folds
from .regions import combine, exact_span
from .feedback import signals
from .joint import display, run


class BudgetTests(unittest.TestCase):
    def test_best_and_ties(self):
        for values in product([-1, 0, 1], repeat=5):
            for k in range(6):
                chosen = top(values, k)
                self.assertEqual(sum(chosen), k)
                self.assertEqual(
                    sum(v for v, b in zip(values, chosen) if b),
                    max(sum(y) for y in combinations(values, k)),
                )
                full = accept(values, threshold(values, k))
                self.assertTrue(all(not v or w for v, w in zip(chosen, full)))
        self.assertEqual(top([4, 4, 4], 2), [True, True, False])
        with self.assertRaises(ValueError):
            top([4], 2)

    def test_signed_utility(self):
        for payoffs in product([-1, 0, 1], repeat=4):
            pos = [v >= 0 for v in payoffs]
            pts = [(int(v == 1), float(v == 1)) for v in payoffs]
            for mask_ in product([True, False], repeat=4):
                result = summary(pts, pos, mask_)
                utility = sum(v for v, b in zip(payoffs, mask_) if b)
                self.assertEqual(result["utility"], utility)
                self.assertEqual(result["exact"], utility + payoffs.count(-1))

    def test_two_signals_are_separate(self):
        self.assertGreater(score([0.5, 0.125]), score([0.125, 0]))
        self.assertEqual(score([0, 0]), 0)
        self.assertEqual(signals([1.0, 0.0, 0.5], [0.5, 1.0, 0.5]), ["absent", "correct", "missed"])
        q = clipped("one two")
        t = dict(spans=[[0, 1], [1, 2]])
        y = [references("a", ["two"]), references("b", ["one"]), references("c", [""])]
        self.assertEqual(
            outcomes("reviews_train", [q] * 3, [t] * 3, [dict(pick=1)] * 3, y),
            ["correct", "missed", "absent"],
        )
        self.assertEqual(points(["the"], y[2:]), [(0, 0.0)])

    def test_sentence_groups(self):
        x = [dict(question="a", group="1")] * 3 + [dict(question="b", group="2")]
        y = [dict(present=b) for b in (False, True, True, False)]
        result = sentence_rank(
            x, y, dict.fromkeys(("selected", "evidence", "adapted"), [2, 1, 1, 4])
        )
        self.assertEqual(result["positive"], 1)
        self.assertEqual(result["total"], 2)
        self.assertEqual(result["stats"]["selected"]["mrr"], 0.5)
        self.assertAlmostEqual(result["stats"]["selected"]["map"], (1 / 2 + 2 / 3) / 2)


class ReadingTests(unittest.TestCase):
    def test_sentinel_and_votes(self):
        self.assertEqual(clean_review("Fine.  ANSWERNOTFOUND "), "Fine.")
        with self.assertRaises(ValueError):
            clean_review("ANSWERNOTFOUND more")
        g = references("abc", ["", "", "a key", "a key"])
        self.assertEqual(g["yes"], 2)
        self.assertEqual(g["votes"], 4)
        self.assertEqual(len(g["answers"]), 1)
        self.assertEqual(exact_span(clipped("a keyring, then a key"), g), [4, 6])

    def test_keep_all_questions(self):
        q = clipped("a " * 1100)
        self.assertTrue(q["clipped"])
        self.assertEqual(len(q["tokens"]), 1024)
        self.assertIsNone(exact_span(q, references("a", ["outside"])))

    def test_no_shared_reviews_or_titles(self):
        rows = [
            dict(group="a", question="Q", title="u"),
            dict(group="b", question="W", title="v"),
            dict(group="c", question="x", title="w"),
        ]
        held = [dict(group="b", question=" w ", title="u")]
        self.assertEqual(mask("reviews", rows, held), [0, 2])
        self.assertEqual(mask("wiki", rows, held), [2])
        self.assertEqual(folds(rows + rows)[:3], folds(rows))
        self.assertEqual(len(set(folds(rows))), 3)
        self.assertEqual(identity("Mix  it"), identity("mix it "))

    def test_one_presentation(self):
        x = prepare("Mira gave him the key.", ["What did she give?"], "paragraph")[0]
        t = dict(spans=[[0, 1], [3, 5]], gaps=[0, 0.5])
        s = dict(pick=1, full=[0, 1], gap=0, lead=0, evidence=0, useful=0)
        v, _ = views(x, t, s, {})
        self.assertNotEqual(v["first"], v["selected"])
        w, _ = views(dict(x, key="answer", group="hidden", domain="test"), t, s, {})
        self.assertEqual(v, w)
        other, _ = views(
            dict(x, tokens=["Different"]),
            dict(spans=[[0, 1]], gaps=[0]),
            dict(s, pick=0, full=[0]),
            {},
        )
        self.assertEqual(v["question"], other["question"])
        self.assertEqual(other["first"], other["selected"])

    def test_reader_tie_preserves_previous(self):
        self.assertEqual(combine([3, 5, 7], [0, 2, 4], [0, -1, 1]), [3, 5, 4])
        with self.assertRaises(ValueError):
            combine([1, 2], [1], [1])

    def test_display_withholds_positions(self):
        x = prepare("Nia’s   red key.", ["Which?", "What?"], "paragraph")
        rows = [dict(span=[3, 5], gate=0, reader="article", volts=[0, 0], margin=0)] * 2
        a = display(x, rows)
        self.assertIsNone(a[0]["answer"])
        self.assertIsNone(a[0]["start"])
        self.assertIsNone(a[0]["end"])
        self.assertEqual(display(x, rows, k=1)[0]["answer"], "red key")
        with self.assertRaises(ValueError):
            display(x, rows, k=1, always=True)

    def test_mixed_input_validation(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "q.json"
            f.write_text(json.dumps([dict(text="abc", question="Which?")]))
            self.assertEqual(batch(f)[0]["text"], "abc")
            for r in [
                [],
                [None],
                [dict(text="abc", question="Which?", label=1)],
                [dict(text=4, question="q")],
            ]:
                f.write_text(json.dumps(r))
                with self.assertRaises(ValueError):
                    batch(f)


@unittest.skipUnless(os.getenv("NERVA_LAB"), "requires fast_memory")
class NativeTests(unittest.TestCase):
    def test_probe_restores_mean(self):
        b = Path(os.environ["NERVA_LAB"])
        job = dict(
            op="support",
            inputs=3,
            lessons=[([0, 1], "correct"), ([0, 1], "missed")],
            rounds=[[0, 1]],
        )
        (m,) = call(b, "allocate", [job])
        (v,) = call(
            b, "allocate", [dict(op="probe", state=m["state"], probes=[[0, 1], [2], [1, 2]])]
        )
        self.assertEqual(v["currents"], [[0.21875, 0], [0, 0], [0.109375, 0]])


KEYS = ["NERVA_LAB", "NERVA_REVISION", "NERVA_SELECTIVE", "NERVA_SUPPORT"]


@unittest.skipUnless(all(os.getenv(k) for k in KEYS), "requires the frozen experiment")
class FrozenTests(unittest.TestCase):
    def test_combined_readers(self):
        binary, old, extra, root = map(lambda k: Path(os.environ[k]), KEYS)
        qs = prepare(
            "Mira Chen founded the Northstar Museum in 1986. The museum is located in Bristol. In 2009, Taro Kim donated a silver key to the museum.",
            [
                "Who founded the Northstar Museum?",
                "Who designed the museum?",
                "When was the museum closed?",
            ],
            "paragraph",
        )
        qs += prepare(
            "I stayed here for two nights. The room was clean and quiet. The staff were extremely friendly. Breakfast was expensive.",
            ["How was the room?", "How was the pool?"],
            "paragraph",
        )

        def predict(items):
            return run(
                binary,
                old,
                extra,
                root / "sensory",
                root / "main",
                root / "gate",
                root / "continued",
                root / "specialist",
                items,
            )

        rows = predict(qs)
        self.assertEqual(rows, predict(qs[::-1])[::-1])
        self.assertEqual(
            [v["answer"] for v in display(qs, rows)],
            ["Mira Chen", "Mira Chen", None, "The room was clean and quiet", None],
        )
        self.assertEqual(
            [r["reader"] for r in rows], ["article", "article", "reviews", "reviews", "reviews"]
        )


if __name__ == "__main__":
    unittest.main()
