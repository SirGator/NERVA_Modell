"""Small controls for the training target, native reader and measurement protocol."""

import io
import math
import os
from pathlib import Path
import tempfile
import unittest
import numpy as np
import torch

from passage_memory import corpus
from . import ask, audit, competition, data, infer, interaction, network, panels, source


class Inputs(unittest.TestCase):
    def test_windows(self):
        for n in (1, 160, 509, 510, 670, 700, 65536):
            for capacity in (160, 294, 509):
                starts = data.starts(n, capacity)
                self.assertEqual(starts[0], 0)
                self.assertEqual(starts[-1], max(n - capacity, 0))
                self.assertTrue(all(0 < b - a <= 160 for a, b in zip(starts, starts[1:])))
        for n, cap in ((0, 300), (20, 159), (65537, 360)):
            with self.assertRaises(ValueError):
                data.starts(n, cap)

    def test_span_crosses_window(self):
        r = data.Case("a", "", corpus.Input("abc def ghi", "Wer?"), (("ef g", 5),))
        w = [data.Window((), 3, ((0, 3), (4, 7)), 0), data.Window((), 3, ((4, 7), (8, 11)), 1)]
        self.assertEqual(data.targets(r, w), [(0, 0), (3, 4)])

    def test_reuse(self):
        r = data.Case("a", "", corpus.Input("Öffnung", "Wann?"))
        old = dict(key="a", question=corpus.digest("Wann?"), digest=corpus.digest("Öffnung"))
        self.assertEqual(source.changed([r], [old]), [])
        self.assertEqual(source.changed([r], [dict(old, digest="wrong")]), [0])
        with self.assertRaises(ValueError):
            source.changed([r], [dict(old, question="wrong")])

    def test_single_window_offsets(self):
        p = corpus.Input("Eine Süßigkeit.", "Was?")
        w = data.Window((), 3, ((0, 4), (5, 8), (8, 14), (14, 15)), 0)
        e = infer.present(p, w, dict(left=1, right=2, null=3, value=7, gap=2), 0)
        self.assertEqual((e["answer"], e["start"], e["end"], e["margin"]), ("Süßigkeit", 5, 14, 4))
        with self.assertRaises(ValueError):
            infer.present(p, w, dict(left=1, right=0), 0)

    def test_bad_frame(self):
        x = np.zeros((4, 34), np.float32)
        raw = infer.encode_frame(x, True)
        self.assertEqual(infer.next_frame(io.BytesIO(raw), True, 3), raw)
        for f, condition, n in ((raw, False, 3), (raw, True, 4), (raw[:-1], True, 3)):
            with self.assertRaises(ValueError):
                infer.next_frame(io.BytesIO(f), condition, n)
        x[0, 0] = np.nan
        with self.assertRaises(ValueError):
            infer.encode_frame(x, True)


class Signals(unittest.TestCase):
    def test_equal_length_projection(self):
        from .length import length_means

        matrix = np.array([[1.0, 2.0, 3.0], [9.0, -2.0, 4.0], [9.0, 9.0, 7.0]])
        a = length_means(matrix)
        np.testing.assert_array_equal(a, [2.0, 3.0, 3.0])
        self.assertEqual(a @ np.array([3, 2, 1]), np.triu(matrix).sum())
        np.testing.assert_array_equal(length_means(np.array([[-0.5]])), [-0.5])

    def test_analytic_rule(self):
        x = torch.zeros((1, 5, 34), requires_grad=False)
        x[0, 2, 0] = 0.5
        x[0, 4, 1] = -0.25
        x[0, 2, 2:18] = 1
        x[0, 4, 18:] = -1
        valid = torch.tensor([[False, False, True, True, True]])
        z = network.scores(x, valid, True)
        self.assertAlmostEqual(
            float(z[0, 2, 4]), 0.25 - sum(math.exp(-2 / t) for t in network.TIMES), places=5
        )
        self.assertEqual(float(network.scores(x, valid, False)[0, 2, 4]), 0.25)
        self.assertEqual(float(network.scores(x, valid, True, decay=False)[0, 2, 4]), -3.75)
        self.assertEqual(float(z[0, 0, 0]), 0.0)
        self.assertEqual(int((z > -1e4).sum()), 7)
        self.assertLess(float(z[0, 4, 2]), -1e4)
        self.assertLess(float(z[0, 1, 2]), -1e4)
        for paired in (True, False):
            y = x.clone().requires_grad_()
            loss = network.objective(y, valid, torch.tensor([[2, 4]]), paired)
            loss.backward()
            self.assertTrue(torch.isfinite(y.grad).all())
            self.assertEqual(bool(y.grad[:, :, 2:].abs().sum() > 0), paired)

    def test_switch(self):
        x = np.zeros((5, 34), np.float32)
        x[1, 0] = 0.98
        x[2, 0] = 1.0
        x[1, 2] = 1
        x[2, 2] = -1
        x[3, 18] = 1
        x[4, 18] = -1
        x[3, 1] = 1
        q = int(audit.exact(x, np.array([1]), np.array([3]), "paired")[0])
        witness = interaction.witness(x, dict(left=0, right=2, value=q))
        self.assertTrue(witness["reversal"])
        self.assertEqual(witness["d"], 3)
        self.assertGreater(witness["lower"], 0)

    @unittest.skipUnless(os.getenv("BINDING_BINARY"), "set BINDING_BINARY for Rust comparison")
    def test_native(self):
        rng = np.random.default_rng(11319)
        with infer.process(Path(os.environ["BINDING_BINARY"])) as choose:
            for n in (1, 2, 11, 45, 158, 512):
                x = rng.uniform(-1, 1, (n + 1, 34)).astype(np.float32)
                x[:, :2] *= 24
                for a in (x, np.zeros_like(x), np.sign(x)):
                    y = choose(infer.encode_frame(a, True))
                    self.assertLessEqual(y["inspected"], n * (n + 1) // 2)
                    for mode in ("paired", "held", "additive"):
                        audit.inspect(a, mode, y[mode])
                    self.assertEqual(
                        y["additive"], choose(infer.encode_frame(a, False))["additive"]
                    )


class Decisions(unittest.TestCase):
    def test_release_boundaries(self):
        from .competition_score import record

        task = ("id", "group", "Wie?", "p", ["a", "b", "c"])
        # Gap among a,b,c is four and the required lead is three.
        for p in range(-10, 11):
            cache = {
                corpus.digest("Wie?") + "-" + corpus.digest(key): {"margin": value}
                for key, value in zip("pabc", (p, 2, -2, -2), strict=True)
            }
            r = record(None, task, cache, {"level": 1, "gap": 3})
            self.assertEqual(r["gap"]["new_after_removal"], int(-1 <= p <= 5))
            self.assertEqual(r["level"]["new_after_removal"], 0)

    def test_competing_passages(self):
        texts = ["abc d", "abc", "e", "b", "a"]
        rows = [data.Case(str(i), "", corpus.Input(t, "abc?")) for i, t in enumerate(texts)]
        tasks = list(competition.tasks(rows))
        self.assertEqual(tasks[0][-1][0], "abc")
        for _, _, _, positive, negative in tasks:
            self.assertNotIn(positive, negative)
            self.assertEqual(len(set(negative)), 3)

    def test_selection_rejects_tie_at_threshold(self):
        class Fake:
            @staticmethod
            def predict(rows):
                reply = dict(answer="X", start=0, end=1, margin=4)
                return [
                    dict(
                        key=r.key, digest=corpus.digest(r.prompt.context), answers={"paired": reply}
                    )
                    for r in rows
                ]

        doc = ask.Source("s", 1, "Xy")
        for k, expected in ((None, "X"), (3, "X"), (4, None), (5, None)):
            report, origin = ask.respond(Fake(), [doc], "W?", k)
            self.assertEqual(report["antwort"], expected)
            self.assertEqual(origin is not None, expected is not None)

    def test_cutoff(self):
        self.assertEqual(panels.threshold([2] * 21), 2)
        for n in (1, 4, 19, 20, 21, 39, 40, 753):
            values = list(range(n))
            threshold = panels.threshold(values)
            self.assertEqual(sum(m > threshold for m in values), n // 20)

    def test_question_text_pair(self):
        task = [("id", "a", "Wer?", "1", ["2", "3", "4"])]
        self.assertEqual(len(panels.question_rows(task * 2, False)), 3)
        self.assertEqual(len(panels.question_rows(task, True)), 4)
        items = [
            dict(
                question=corpus.digest("Wer?"),
                digest=corpus.digest(s),
                answers={"paired": {"margin": 2}},
            )
            for s in ("1", "2", "3", "4")
        ]
        self.assertEqual(
            panels.values(task, items)[0]["selected"],
            corpus.digest("1") == min(v["digest"] for v in items),
        )
        cache = competition.decisions(items)
        self.assertEqual(
            competition.ranked(cache, "Wer?", ["3", "1", "2", "4"])[0][1],
            min(v["digest"] for v in items),
        )

    def test_selective(self):
        rows = [
            dict(positive=9, rival=2, selected=True),
            dict(positive=7, rival=8, selected=False),
            dict(positive=6, rival=4, selected=True),
        ]
        self.assertEqual(
            panels.evaluate(rows, 6),
            dict(n=3, selected=2, accepted=2, accepted_correct=1, wrong_source_only=1),
        )

    def test_proof(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "beleg.html"
            report = dict(frage="Was?", quelle="<X>", antwort="Wort", zeichen=[3, 7])
            ask.text_proof(path, report, "<b>Wort & Text")
            self.assertIn("&lt;b&gt;<mark>Wort</mark> &amp; Text", path.read_text())
            with self.assertRaises(FileExistsError):
                ask.text_proof(path, report, "<b>Wort & Text")


if __name__ == "__main__":
    unittest.main()
