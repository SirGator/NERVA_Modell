"""Protocol and persistence tests, including the deployed native models when available."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from . import activation, ask, background, change, encoding as enc, fit, memory, native, regime


def fixed(k):
    v = np.zeros(384, dtype="<i2")
    v[ord(k[0]) % 384] = 1024
    return v


class Protocol(unittest.TestCase):
    def test_address(self):
        self.assertEqual(enc.key(" Wer  liebt Übung? "), enc.key("WER liebt U\u0308bung?"))
        self.assertNotEqual(enc.key("Linie 3"), enc.key("Linie 13"))
        for q in ["?", "", 42, "\x00hi", "a" * 1025]:
            with self.assertRaises(ValueError):
                enc.key(q)

    def test_invalid_answer(self):
        for v in [None, "", " ", "\x00", "a" * 8193]:
            with self.assertRaises(ValueError):
                enc.answer(v)

    def test_projection(self):
        a, b = fixed("a"), fixed("b")
        enc.valid(np.stack([a, b]))
        with self.assertRaises(ValueError):
            enc.valid(np.zeros((2, 384), dtype="<i2"))
        with self.assertRaises(ValueError):
            activation.Bank(["a", "a"], np.stack([a, b]))

    def test_lexical_ties(self):
        for order in (list("abcdefghijk"), list("kjihgfedcba")):
            bank = activation.Bank(order, np.stack([fixed("z")] * len(order)))
            (got,) = bank.retrieve(["xx"], fixed("x")[None])
            self.assertEqual(bank.keys[got["semantic"]], "a")
            self.assertEqual(bank.keys[got["hybrid"]], "a")
            self.assertTrue(all(0 <= v <= 256 for v in got["x"]))

    def test_exact_address_has_priority(self):
        row = {"exact": 5, "hybrid": 3, "semantic": 3, "learned": 7}
        self.assertEqual(native.decide(row, "learned", 20), 5)
        self.assertIsNone(background.decide(row, 7, "learned", 1, 5))
        row["exact"] = None
        self.assertEqual(native.decide(row, "learned", 7), 3)
        self.assertIsNone(native.decide(row, "learned", 8))

    def test_tied_threshold(self):
        events = [dict(exact=None, hybrid=0, learned=2) for _ in range(3)]
        labels = [[0, "changed"], [0, "unrelated"], [0, "related"]]
        self.assertEqual(fit.select(events, labels, "learned"), dict(cut=3, utility=0.5))

    def test_second_proposal_not_a_source(self):
        with self.assertRaises(ValueError):
            ask.action(None, {"frage": "a", "antwort": "falsch"}, "vorsichtig", None)
        with self.assertRaises(ValueError):
            ask.action(None, {"frage": "a", "lehren": "x", "beobachten": "y"}, "vorsichtig", None)
        for extra in (
            dict(regel="mittel"),
            dict(lehren="x", regel=None),
            dict(beobachten="x", regel="mittel"),
            dict(lehren="x", regel="irgendwas"),
        ):
            with self.assertRaises(ValueError):
                ask.action(None, dict(frage="a", **extra), "vorsichtig", None)

    def test_independent_count(self):
        series = np.array([[[0, 0, 1, 1, 0, 1, 1, 1]]], dtype=np.uint8)
        out = change.reference(series, 3, False)
        # After switching to 1 the protection resets to one observation.
        self.assertEqual(out[0, 0].tolist(), [0, 0, 1, 0, 1, 1, 1])
        self.assertEqual(change.reference(series, 1, False).tolist(), series[..., 1:].tolist())

    def test_independent_posterior(self):
        s = np.asarray([[0, 0, 1, 0, 0, 0, 0], [0, 0, 1, 1, 1, 1, 1]])
        self.assertEqual(regime.check(s, "joint")[:, -1].tolist(), [0, 1])


@unittest.skipUnless(
    os.environ.get("EDIT_MODEL") and os.environ.get("PASSAGE_REPRESENTATION"),
    "requires the prepared local circuits",
)
class Application(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(os.environ["EDIT_MODEL"])
        cls.trace = cls.root / "edit_trace"
        cls.encoder = enc.Encoder(Path(os.environ["PASSAGE_REPRESENTATION"]))
        cls.reference = background.Background(cls.root)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "Erinnerung mit Umlaut ä.sqlite"
        self.q = "Wann öffnet das Lesecafé in Lindenau?"

    def connect(self, create=True):
        return memory.Memory(self.path, self.trace, create)

    def reader(self, db):
        r = memory.Reader(
            db,
            self.encoder,
            self.root / "edit_read",
            self.root / "gate.json",
            self.root / "care.json",
            self.root,
        )
        r.surround = self.reference
        return r

    def test_native_counter_switches_with_new_strength(self):
        events = [0, 0, 1, 1, 0, 1, 1, 1]
        result = native.request(
            self.root / "edit_read",
            kind="replay",
            laws=[dict(cap=3, fixed=False)],
            streams=[events],
        )
        self.assertEqual(result, change.reference(np.array([[events]]), 3, False).tolist())

    def test_restart_and_overwrite(self):
        with self.connect() as db:
            db.store(self.q, "Morgens um 9.", self.encoder, True)
            db.store("Wo ist die Station?", "Am Bach.", self.encoder, True)
        with self.connect(False) as db:
            self.assertEqual(self.reader(db).ask(self.q.upper())["answer"], "Morgens um 9.")
            db.store(self.q, "Ab Montag um 8 Uhr.", self.encoder, True)
        with self.connect(False) as db:
            r = self.reader(db)
            self.assertEqual(r.ask(self.q)["answer"], "Ab Montag um 8 Uhr.")
            self.assertEqual(r.ask("Wo ist die Station?")["answer"], "Am Bach.")
            self.assertEqual(db.db.execute("SELECT COUNT(*) FROM notes").fetchone()[0], 2)

    def test_observe_and_replace(self):
        with self.connect() as db:
            db.store(self.q, "9", self.encoder, True)
            first = db.store(self.q, "8", self.encoder, False)
            self.assertEqual(first["answer"], "9")
        with self.connect(False) as db:
            for _ in range(10):
                db.store(self.q, "8", self.encoder, False)
            self.assertEqual(self.reader(db).ask(self.q)["answer"], "8")
            self.assertTrue(db.store(self.q, "12", self.encoder, False)["reset"])
            self.assertEqual(db.lookup(enc.key(self.q))["options"], ["8", "12"])
            self.assertEqual(db.store(self.q, "12", self.encoder, True)["answer"], "12")
            self.assertEqual(db.lookup(enc.key(self.q))["options"], ["12"])

    def test_persistent_mixture(self):
        events = [0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1]
        batch = native.request(self.trace, kind="compare", streams=[events])[0]
        for idx, rule in [(0, "einfach"), (3, "adaptiv"), (4, "mittel")]:
            with self.connect() as db:
                teach = ask.action(
                    self.reader(db), dict(frage=self.q, lehren="0", regel=rule), "vorsichtig", None
                )
                self.assertEqual(teach["rule"], rule)
            for i, v in enumerate(events[1:]):
                with self.connect(False) as db:
                    result = db.store(self.q, str(v), self.encoder, False)
                    self.assertEqual(result["rule"], rule)
                    self.assertEqual(result["answer"], str(batch["answers"][idx][i]))
            with self.connect(False) as db:
                self.assertTrue(db.store(self.q, "2", self.encoder, False)["reset"])
                self.assertEqual(db.store(self.q, "3", self.encoder, True)["rule"], rule)
                self.assertEqual(self.reader(db).ask(self.q)["answer"], "3")

    def test_document_filter_preserves_hint(self):
        with self.connect() as db:
            db.store(self.q, "9", self.encoder, True)
            out = self.reader(db).ask(
                "Wann macht das Lesecafé in Lindenau auf?",
                source=lambda _: dict(answer=None, candidate="1987"),
            )
            self.assertIsNone(out["answer"])
            self.assertEqual(out["memory"]["answer"], "9")
            self.assertEqual(out["document"]["candidate"], "1987")

    def test_circuit_failure_rolls_back(self):
        with self.connect() as db:
            db.store(self.q, "A", self.encoder, True)
            with patch.object(memory.native, "request", side_effect=OSError("interrupted")):
                with self.assertRaises(OSError):
                    db.store(self.q, "B", self.encoder, True)
            self.assertEqual(self.reader(db).ask(self.q)["answer"], "A")
            self.assertFalse(db.db.in_transaction)

    def test_foreign_update_invalidates_cache(self):
        rephrased = "Wann macht das Lesecafé in Lindenau auf?"
        with self.connect() as left, self.connect(False) as right:
            left.store(self.q, "9", self.encoder, True)
            reader = self.reader(left)
            self.assertEqual(reader.ask(rephrased)["answer"], "9")
            right.store(self.q, "8", self.encoder, True)
            self.assertEqual(reader.ask(rephrased)["answer"], "8")

    def test_controlled_transfer(self):
        with self.connect() as db:
            db.store(self.q, "9", self.encoder, True)
            r = self.reader(db)
            self.assertIsNone(r.ask("Wann öffnet das Lesecafé in Mahlow?")["answer"])
            self.assertIsNone(r.ask("Wann macht das Lesecafé in Lindenau auf?", "exakt")["answer"])
            self.assertIsNone(r.ask("Wie hoch ist der Eiffelturm?")["answer"])
            self.assertFalse(self.reference.compatible("gleis 12", "gleis 13"))
            item = r.ask("Wann macht das Lesecafé in Lindenau auf?")
            self.assertEqual((item["source"], item["answer"]), ("similar", "9"))

    def test_sources_win_conflicts_and_no_accidental_teaching(self):
        with self.connect() as db:
            db.store(self.q, "9", self.encoder, True)
            r = self.reader(db)
            q = "Wann macht das Lesecafé in Lindenau auf?"
            out = r.ask(q, source=lambda _: {"answer": "10"})
            self.assertEqual(out["source"], "document")
            self.assertEqual(out["answer"], "10")
            self.assertEqual(out["memory"]["answer"], "9")
            self.assertIsNone(db.lookup(enc.key(q)))
            self.assertEqual(r.ask(self.q, source=lambda _: self.fail())["answer"], "9")

    def test_corrupt_state(self):
        with self.connect() as db:
            db.store(self.q, "9", self.encoder, True)
            with db.db:
                db.db.execute("UPDATE notes SET payload='{}'")
            with self.assertRaises(ValueError):
                self.reader(db).ask(self.q)

    def test_no_read_creation(self):
        with self.assertRaises(ValueError):
            self.connect(False)
        self.assertFalse(self.path.exists())

    def test_exact_uses_background_key(self):
        k = self.reference.keys[0]
        with self.connect() as db:
            db.store(self.q, "Morgens", self.encoder, True)
            r = self.reader(db)
            self.assertIsNone(r.ask(k)["answer"])
            db.store(k, "Neue Antwort", self.encoder, True)
            self.assertEqual(r.ask(k)["answer"], "Neue Antwort")
            self.assertIsNotNone(r.ask("Wann macht das Lesecafé in Lindenau auf?")["answer"])


if __name__ == "__main__":
    unittest.main()
