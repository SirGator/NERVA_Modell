"""Protocol invariants. ANSWER_BINARY additionally checks the native recurrence."""

import os
from pathlib import Path
import tempfile
import unittest
import torch

from . import (
    ask,
    audit,
    casing,
    corpus,
    decode,
    encode,
    form,
    lessons,
    measure,
    review,
    sources,
    writer,
)
from passage_memory import corpus as source


class Answers(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(3)
        self.r = corpus.Case(
            "a", "g", "fit", corpus.Prompt(("Von wem?", "Wann?"), ("A & B", "2020"))
        )
        self.lex = [".", "war"]

    def test_strict_history(self):
        y = torch.tensor([[3, 4, 0, -100], [3, 4, 1, 1]])
        h = writer.histories(y, 6)
        self.assertTrue(torch.equal(h[0, :3], h[1, :3]))
        self.assertEqual(h[0, 0].abs().sum(), 0)
        self.assertEqual(h[0, 2, 0, 3], 0.25)
        self.assertEqual(h[0, 3, 0, 0], 1)
        self.assertEqual(h[1, 3, 0, 1], 1)
        row = self.r
        features = [torch.ones((len(corpus.layout(row.prompt, [])[0]), encode.WIDTH))] * 2
        inputs, _ = writer.pack([row, row], features, self.lex, {}, "cpu")
        net = writer.Writer(self.lex, {}).eval()
        z = net(inputs, y, "both")
        torch.testing.assert_close(z[0, :3], z[1, :3])
        self.assertFalse(torch.equal(z[0, 3], z[1, 3]))
        blank = net(inputs, y, "clear")
        torch.testing.assert_close(blank[0], blank[1])

    @unittest.skipUnless(os.environ.get("ANSWER_BINARY"), "native binary")
    def test_analytic_agreement(self):
        y = torch.randint(0, 26, (9, 48))
        y[3, 4:] = 65535
        expected = writer.histories(y, 26)
        with decode.bridge(Path(os.environ["ANSWER_BINARY"])) as proc:
            cells = decode.Cells(proc, 9, 26, "cpu")
            for t in range(y.shape[1]):
                torch.testing.assert_close(cells.history, expected[:, t], rtol=0, atol=0.00001)
                cells.emit(y[:, t])

    def test_quote_integrity_and_constraints(self):
        chosen = [5, 2, 1, 3, 0]
        w = decode.present(self.r, self.lex, chosen, [5, 0, 2, 3, 0], True)
        audit.one(self.r, w, self.lex, True)
        self.assertEqual(w["forced"], 2)
        with self.assertRaises(ValueError):
            audit.one(self.r, {**w, "raw": [4, 0, 2, 3, 0]}, self.lex, True)
        with self.assertRaises(ValueError):
            decode.present(self.r, self.lex, [1, 1, 2, 0], [1, 1, 2, 0], True)
        with self.assertRaises(ValueError):
            audit.one(self.r, {**w, "sentence": "x"}, self.lex, True)
        self.assertEqual(decode.present(self.r, self.lex, [1, 2], [1, 2], True)["sentence"], "")
        self.assertNotIn("<", ask.highlighted("Hallo <script>", []))
        changed, _ = casing.apply(w, {"a & b": "a & b"})
        self.assertIn("A & B", changed)

    def test_cover_before_stop(self):
        class Bank:
            def inputs(_, x):
                return (None,) * 5 + (torch.tensor([[True, True, True], [True, True, False]]),)

            def act(_, bank, history, step, mode):
                return torch.tensor([[[3.0, 2.0, 1.0]], [[4.0, 1.0, -1e4]]])

        picks, raw = decode.generate(Bank(), [torch.zeros(2)], "both")
        self.assertEqual(picks, [[1, 2, 0], [1, 0, 65535]])
        self.assertEqual(raw, [[0, 0, 0], [0, 0, 65535]])

    def test_separation_and_moderation(self):
        fit, dev, test = [lessons.samples(s) for s in ("fit", "dev", "test")]
        self.assertFalse({x.group for x in fit + dev} & {x.group for x in test})
        for x in sources.just_input(test):
            self.assertFalse(x.target or x.contexts or x.plan)
        with self.assertRaises(ValueError):
            casing.collect(test)
        self.assertEqual(measure.chrf("Äpfel, 2", "Äpfel,2"), 1)
        self.assertEqual(measure.score("", "Z")["chrf"], 0)
        self.assertFalse(ask.admitted(1, 3, 5, 3, "wort"))
        self.assertFalse(ask.admitted(2, 2, 5, 5, "streng"))
        self.assertTrue(ask.admitted(2, 3, 0, 99, "wort"))

    def test_form_gate_requires_sufficient_training(self):
        examples = [self.r] * 20
        priors = form.counts(examples)
        self.assertFalse(form.possible("Wann?", "Eine Person", priors))
        self.assertTrue(form.possible("Wann?", "2027", priors))
        self.assertFalse(form.possible("Von wem?", "2027", priors))
        self.assertTrue(form.possible("Wofür?", "2027", priors))
        self.assertTrue(form.possible("Wann?", "Eine Person", form.counts(examples[:-1])))
        with self.assertRaises(ValueError):
            form.counts(lessons.samples("test"))

    def test_source_can_repeat(self):
        prompts = [("a", self.r.prompt.questions, ["abcd", "efgh"])]
        responses = [
            dict(
                key=f"a/{i}/{j}",
                question=source.digest(q),
                digest=source.digest(t),
                answers=dict(paired=dict(start=0, end=2, answer=t[:2], margin=2 - j)),
            )
            for i, q in enumerate(self.r.prompt.questions)
            for j, t in enumerate(prompts[0][2])
        ]
        selected = sources.choices(prompts, responses)
        self.assertEqual([x["source"] for x in selected["a"]], [0, 0])
        responses[0]["answers"]["paired"]["answer"] = "changed"
        with self.assertRaises(ValueError):
            sources.choices(prompts, responses)

    def test_review(self):
        rows = [self.r]
        packet = [[1, "q", "a", "A", "B"]]
        marks = ["0011" if review.switched(self.r.key) else "1100"]
        verdict = review.assess(
            "real", rows, packet, dict(packet=review.digest(packet), marks=marks)
        )
        self.assertEqual(verdict["writer"]["both"], 1)
        self.assertEqual(verdict["comparison"]["both"], 0)
        with self.assertRaises(ValueError):
            review.assess("real", rows, packet, dict(packet="bad", marks=marks))

    def test_reports_never_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "test.html"
            p.write_text("unchanged")
            with self.assertRaises(FileExistsError):
                ask.proof(p, dict(entwurf="", teile=[], belege=[]), [])
            self.assertEqual(p.read_text(), "unchanged")


if __name__ == "__main__":
    unittest.main()
