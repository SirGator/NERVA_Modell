"""Protocol invariants, native memory and restarted command-line sessions."""

from itertools import product
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from allocation.corpus import Utterance
from capability_lab.experiment import read
from .application import curriculum
from .ask import apply_memory
from .assessment import evaluate
from .blind import shift
from .corpus import tokenize, annotate, decode, encode, block
from .contrasts import span_counts, f1_delta
from .integration import combine, schedule, personal, sentence_key
from .memory import read_after, job, question
from .overlap import decompose
from .revision import course
from .signals import legal, best_path


def line(text):
    return tokenize(Utterance(text, text))


class Protocol(unittest.TestCase):
    def test_comparable_lessons(self):
        a, b = line("Bad Tölz"), line("bad TÖLZ!")
        y = {q.key: (0, [(0, 2, "place_name")]) for q in (a, b)}
        lessons = curriculum([a, b], [0, 0], ["place_name"], [[0, 0], [0, 0]], y)
        self.assertEqual(lessons, [(a, 0, 0, 1)])

    def test_gap_decomposition(self):
        rows = [line(str(i)) for i in range(4)]
        truth = {q.key: (1, []) for q in rows}
        a = [[j, []] for j in (1, 1, 0, 0)]
        b = [[j, []] for j in (1, 0, 1, 0)]
        b[0][1] = [[0, 1, "place_name"]]
        result = decompose(rows, truth, a, b)
        self.assertTrue(all(row["n"] == 1 for row in result.values()))
        self.assertEqual(sum(r["gain"] - r["loss"] for r in result.values()), 1)

    def test_alignment(self):
        q = line("Wie wird’s in Bad-Tölz, Straße 1?")
        spans = annotate(q, "wie wird's in [place_name : Bad-Tölz], Straße 1?")
        self.assertEqual(spans, [(4, 6, "place_name")])
        self.assertEqual(q.fragment(4, 6), "Bad-Tölz")
        self.assertIn("strasse", q.terms)
        self.assertEqual(decode(encode(q, spans, ["place_name"]), ["place_name"]), spans)
        for text in ("anderer Inhalt", "[ort: ]", q.text + " [ort:"):
            with self.assertRaises(ValueError):
                annotate(q, text)

    def test_independent_continuations(self):
        self.assertEqual(
            decode([2, 4, 4, 0, 4], ["a", "b"]), [(0, 1, "a"), (1, 3, "b"), (4, 5, "b")]
        )

    def test_viterbi_matches_exhaustive_search(self):
        rng = np.random.default_rng(14007)
        paths = list(product(range(5), repeat=4))
        for _ in range(10):
            emissions = rng.normal(size=(4, 5))
            transitions = rng.normal(size=(6, 5))

            def score(path):
                total = 0
                prev = 5
                for i, x in enumerate(path):
                    if x in (2, 4) and prev not in (x - 1, x):
                        return -np.inf
                    total += transitions[prev, x] + emissions[i, x]
                    prev = x
                return total

            result = best_path(emissions, legal(transitions))
            self.assertEqual(tuple(result), max(paths, key=score))

    def test_mixture(self):
        direct = np.array([[0.0, 2.0, 1.0]])
        seq = np.array([[2.0, 0.0, 1.0]])
        t = np.ones((4, 3))
        scores, transitions = combine(direct, seq, t, 0.25, -0.125)
        np.testing.assert_array_equal(scores, [[0.375, 1.5, 1.0]])
        np.testing.assert_array_equal(transitions, np.full_like(t, 0.25))
        np.testing.assert_array_equal(direct, [[0.0, 2.0, 1.0]])

    def test_shift_preserves_counts(self):
        lines = [line(f"Frage {n}") for n in range(25)]
        a = list(range(len(lines)))
        b = shift(lines, a)
        self.assertEqual(sorted(b), a)
        self.assertTrue(all(i != j for i, j in zip(a, b)))

    def test_whole_frame_and_counts(self):
        a, b = line("wo ist Köln"), line("wo ist Essen")
        y = [(2, 3, "place_name")]
        gold = {a.key: (3, y), b.key: (3, y)}
        answers = [[3, y], [2, y]]
        data, flags = evaluate([a, b], gold, answers, set(), set())
        self.assertEqual((flags, data["roles"], data["f1"]), ([True, False], 2, 1.0))
        rows = span_counts([y, y], answers, ["q", "q"])
        np.testing.assert_array_equal(rows, [[4, 4]])
        self.assertEqual(f1_delta(rows, np.array([[0, 2]])), dict(mean=1.0, interval=[1.0, 1.0]))
        with self.assertRaises(ValueError):
            evaluate([a], gold, [[3, y + y]], set(), set())

    def test_same_prefix_different_truth(self):
        words = [(w, 0, 1, 1, 2, 2) for w in "abcd"]
        for action in ("silent", "repeat", "ask"):
            a, p, g = course(words, 14018, 0, action)
            b, q, h = course(words, 14018, 1, action)
            self.assertEqual(p, q)
            self.assertEqual(a == b, action != "ask")
            self.assertTrue(all(x[0] != y[0] and x[1] == y[1] for x, y in zip(g, h)))
            self.assertEqual(sum(r[2] is None for r in g), 2)

    def test_address_scope(self):
        a, b, c = line("Rot Rot"), line("rot, rot!"), line("mehr Rot")
        self.assertEqual(sentence_key(a, 0), sentence_key(b, 0))
        keys = {sentence_key(a, 0), sentence_key(a, 1), sentence_key(c, 1), personal("rot")}
        self.assertEqual(len(keys), 4)

    def test_multiple_independent_examples_for_transfer(self):
        lines = [line("hier Berlin"), line("Hier Berlin!"), line("nach Berlin")]
        truth = {q.key: (2, [(1, 2, "place_name")]) for q in lines}

        def events(q):
            return schedule(q, truth, [2] * len(q), ["place_name"], [[0, 0]] * len(q), "consistent")

        self.assertEqual(events(lines[:2]), [])
        self.assertEqual(len(events(lines)), 1)
        truth[lines[-1].key] = (2, [])
        self.assertEqual(events(lines), [])


@unittest.skipUnless(os.getenv("NERVA_LAB"), "requires native executable")
class Native(unittest.TestCase):
    def setUp(self):
        self.binary = Path(os.environ["NERVA_LAB"])

    def test_anchor_held_until_reply(self):
        lessons = [[7, 1, 3], [7, 2, 5], [7, 2, 5]]
        probes = [(7, 1), (7, 2), (7, 3)]
        (pending,) = read_after(self.binary, [job("recheck", 2, lessons, probes)])
        self.assertEqual(pending["choices"], [None, 5, None])
        self.assertIsNotNone(question(pending["image"], 7))
        split, merged = read_after(
            self.binary, [job("recheck", 2, [[7, 1, y]], probes, pending["image"]) for y in (3, 5)]
        )
        self.assertEqual((split["choices"], split["used"]), ([3, 5, None], 2))
        self.assertEqual((merged["choices"], merged["used"]), ([5, 5, 5], 1))

    def test_full_bank_rejects_without_overwrite(self):
        state = job("recheck", 1, [[7, 1, 3], [7, 2, 5], [8, 1, 2]], [(7, 1), (8, 1)])
        (r,) = read_after(self.binary, [state])
        self.assertEqual(r["costs"]["refused"], 2)
        self.assertEqual(r["choices"], [3, None])

    def test_memory_isolation(self):
        with TemporaryDirectory() as d:
            folder = Path(d) / "store"

            def apply(binding="unit", **kw):
                return apply_memory(
                    self.binary,
                    line("hier Bern"),
                    ["intent"],
                    0,
                    ["place_name"],
                    [0, 0],
                    binding,
                    folder,
                    **kw,
                )

            with self.assertRaises(ValueError):
                apply(position=2, role="place_name", continuation=True)
            self.assertEqual(list(folder.iterdir()), [])
            apply(position=2, role="place_name", general=True)
            apply(position=2, role="kein")
            self.assertEqual(apply(general=True)[0], [0, 0])
            file = folder / "kontakte.json"
            original = file.read_bytes()
            with self.assertRaises(ValueError):
                apply(binding="other", position=1, role="kein")
            self.assertEqual(file.read_bytes(), original)
            obj = json.loads(original)
            obj["image"]["steps"] += 1
            file.write_text(json.dumps(obj))
            with self.assertRaises(ValueError):
                apply()


@unittest.skipUnless(os.getenv("NERVA_TASK_CLI"), "requires installed launcher")
class Application(unittest.TestCase):
    def ask(self, *args):
        p = subprocess.run(
            [os.environ["NERVA_TASK_CLI"], "--json", *args], capture_output=True, encoding="utf-8"
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        self.assertFalse(result["executed"])
        return result

    def test_exact_persists(self):
        with TemporaryDirectory() as d:
            folder = Path(d) / "learn"
            phrase = "Wie wird das Wetter morgen in Berlin?"
            options = ["--speicher", folder]
            self.assertEqual(self.ask(phrase)["tokens"][-1]["role"], "place_name")
            self.ask(phrase, *options, "--position", "7", "--rolle", "person")
            file = folder / "kontakte.json"
            original = file.read_bytes()
            self.assertEqual(self.ask(phrase.upper(), *options)["tokens"][-1]["role"], "person")
            self.assertEqual(self.ask("Wie wird das Wetter in Berlin?", *options)["used"], 1)
            self.assertEqual(
                self.ask("Wie wird das Wetter in Berlin?", *options)["sources"][-1], "Modell"
            )
            self.assertEqual(file.read_bytes(), original)

    def test_general_recheck_from_terminal(self):
        with TemporaryDirectory() as d:
            opts = ["--speicher", Path(d) / "lernen", "--allgemein"]
            old = "Wie wird das Wetter morgen in Berlin?"
            new = "Spiele Musik von Berlin"
            teach = [old, *opts, "--position", "7", "--rolle", "place_name"]
            self.ask(*teach)
            change = self.ask(new, *opts, "--position", "4", "--rolle", "artist_name")
            self.assertEqual(change["questions"][0]["intent"], "weather_query")
            self.assertTrue(self.ask(old, *opts)["provisional"])
            self.assertFalse(self.ask(*teach)["questions"])
            self.assertEqual(self.ask(new, *opts)["tokens"][-1]["role"], "artist_name")
            self.assertEqual(self.ask(old, *opts)["tokens"][-1]["role"], "place_name")
            self.assertEqual(self.ask(new, *opts[:-1])["sources"][-1], "Modell")

    @unittest.skipUnless(
        os.getenv("NERVA_TASK_STUDY") and os.getenv("MASSIVE_DE"), "requires study records"
    )
    def test_matches_sealed_answers(self):
        root = Path(os.environ["NERVA_TASK_STUDY"])
        lines, names, _ = block(Path(os.environ["MASSIVE_DE"]), "test")
        answers = read(root / "mixed" / "transfer.json.gz")["answers"]["mixed"]
        for i in [0, 1401, len(lines) - 1]:
            response = self.ask("--", lines[i].text)
            y = response["intent"]
            parts = [[r["first"] - 1, r["last"], r["role"]] for r in response["arguments"]]
            self.assertEqual([names.index(y) if y else None, parts], answers[i])


if __name__ == "__main__":
    unittest.main()
