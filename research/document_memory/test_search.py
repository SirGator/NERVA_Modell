"""Protocol tests. No benchmark or external model needed."""
from itertools import product
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from passage_memory import corpus as c, evidence
from . import corpus, extend, library, policy, score, search


class MockReader:
    def __init__(self, drives):
        self.texts = [f"Quelle {i}" for i in range(len(drives))]
        self.drives, self.count = drives, 0
        self.openings = []

    def batch(self, pairs, gate):
        self.count += len(pairs)
        self.openings.extend(pairs)
        return [dict(address=i, start=0, end=6, answer="Quelle", drive=self.drives[i])
                for q, i in pairs]


def ranking(q, points):
    seq = list(range(len(points)))
    return dict(order=seq, coarse=points, query=c.digest(q),
                views={v:seq[:8] for v in search.VIEWS})


def gate():
    return dict(part="combined", weights=[-.1]+[-.3, .7, -.5]*14,
                mean=[0.]*14, scale=[1.]*14)


class SearchTest(unittest.TestCase):
    def test_equal_ranks(self):
        order, values = search.rank(np.array([1., 1.+1e-8, .2, 0., -1.]))
        self.assertEqual(order.tolist(), list(range(5)))
        self.assertEqual(values.tolist(), [1024, 1024, 682, 0, 0])

    def test_index_determinism(self):
        texts = sorted(["Felsenau", "In Norderstedt steht der Turm.", "Turm"], key=c.digest)
        def encode(t):
            return np.ones((len(c.words(t)), 384), dtype=np.float16)
        with self.assertRaises(ValueError):
            search.Bank(texts[::-1], encode)
        bank = search.Bank(texts, encode)
        row, = bank.candidates(["Felsenau"])
        self.assertEqual(texts[row["views"]["bm25"][0]], "Felsenau")
        policy.validate(row, "Felsenau", 3)
        self.assertEqual(bank.candidates(["Felsenau"]*65)[64], row)

    def test_bad_positions(self):
        r = ranking("abc", [130, 45, 80])
        with self.assertRaises(ValueError):
            policy.validate(r, "abc", 3)
        with self.assertRaises(ValueError):
            policy.validate(ranking("abc",[2]), "xyz", 1)
        with self.assertRaises(ValueError):
            policy.check_rows(["Text"], [("abc",0)],
                              [dict(address=0, start=1, end=5, answer="ext")])

    def test_identical_stop(self):
        for n in range(1,6):
            r = ranking("q", list(reversed(range(n))))
            for vals in product([-1.,0.,1.], repeat=n):
                net = MockReader(vals)
                rows, = policy.active(net, ["q"], [r], None, 4)
                self.assertEqual(net.count,len(rows))
                full, = policy.full(net, ["q"], [r], None)
                result = policy.audit(r, full, 4, rows)
                self.assertTrue(result["certified"])
                self.assertEqual(result["winner"], max(range(n),key=lambda j:n-1-j-int(2*(1-vals[j]))))

    def test_tied_early_stop_and_mixed_lengths(self):
        net = MockReader([0.,1.])
        rows = policy.active(net, ["a","b"], [ranking("a",[10,8]), ranking("b",[9,8])], None, 4)
        self.assertEqual(list(map(len,rows)), [1,2])
        self.assertEqual(net.openings, [("a",0),("b",0),("b",1)])
        self.assertEqual(policy.choose(ranking("b",[9,8]),rows[1],4)["winner"],1)

    def test_loss_at_cap(self):
        net = MockReader([-1.]*8+[1.])
        r = ranking("a",[1]*8+[0])
        rows, = policy.active(net, ["a"], [r], gate(), 2)
        hit = policy.choose(r, rows, 2)
        self.assertEqual(hit, dict(opened=8,winner=0,value=-1,certified=False))
        with patch.object(extend.Ceiling, "before", return_value=1.):
            stop, = extend.resume(net, ["a"], [r], [rows], gate(), 2)
        self.assertEqual((stop["place"],stop["reads"],stop["score"]), (8,1,0))

    def test_skip_is_local(self):
        net = MockReader([-1.]*9+[1.])
        r = ranking("a",[1]*8+[0,0])
        rows, = policy.active(net, ["a"], [r], gate(), 2)
        with patch.object(extend.Ceiling, "before", side_effect=[-1.,1.]):
            stop, = extend.resume(net, ["a"], [r], [rows], gate(), 2, sample=True)
        self.assertEqual((stop["place"],stop["reads"],stop["screened"]), (9,1,2))
        self.assertTrue(stop["audited"])
        self.assertEqual(net.openings[-2:], [("a",9),("a",8)])

    def test_ceiling(self):
        g = gate()
        bound = extend.Ceiling(g)
        for group in product([-1.5,-1.,0.,1.],repeat=4):
            x = [-.1]*14
            for i,v in zip(sorted(bound.UNKNOWN), group, strict=True):
                x[i] = v
            entry = dict(activation=x[:2],surface=x[2:8],semantic=x[8:])
            actual = sum(g["weights"][i] for i in evidence.cue(x,g["mean"],g["scale"]))
            self.assertGreaterEqual(bound.limit(entry), actual+1e-4)

    def test_nonfinite_or_negative(self):
        self.assertEqual([policy.penalty(v,4) for v in [-3.,0.,.1,3.]], [4,2,1,0])
        for v,s in [(float("nan"),4),(float("inf"),4),(0.,-1)]:
            with self.assertRaises(ValueError):
                policy.penalty(v,s)

    def test_article_bootstrap(self):
        values = [dict(f1=1.)]*3
        diff = score.comparison(["a","a","b"],values,[dict(f1=.5)]*3)
        self.assertEqual(diff["interval"], [.5,.5])
        self.assertEqual((diff["wins"],diff["articles"]), (3,2))

    def test_atomic_results(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)/"protocol.json"
            corpus.write(path, {"a":"ü"})
            with self.assertRaises(ValueError):
                corpus.write(path, {})
            self.assertEqual(corpus.read(path), {"a":"ü"})


class LocalTest(unittest.TestCase):
    def test_location_with_original_newlines(self):
        raw = "Erste\r\nÄpfel\rzwei\ndrei."
        src = library.Source(Path("notiz.md"), raw, raw.index("Ä"))
        result = src.locate(dict(start=0,end=10,answer="Äpfel\rzwei"))
        self.assertEqual((result["line"],result["end_line"]), (2,3))
        self.assertEqual(raw[result["start"]:result["end"]],"Äpfel\rzwei")

    def test_overlap(self):
        pieces = list(library.chunks("eins zwei drei vier fünf",3,1))
        self.assertEqual(pieces,[("eins zwei drei",0),("drei vier fünf",10)])

    def test_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a,b = root/"a.md",root/"b.txt"
            (root/".versteckt.md").write_text("Kein Text")
            (root/"link.txt").symlink_to(a)
            a.write_text("Montag")
            b.write_text("Montag")
            texts, refs = library.collect([root,a])
            self.assertEqual((texts,len(refs[0])),(["Montag"],2))
            with self.assertRaises(ValueError):
                library.collect([root/"link.txt"])
            a.write_text("Freitag")
            b.unlink()
            self.assertEqual(library.collect([root])[0], ["Freitag"])

    def test_cache_integrity(self):
        calls = []
        def dummy(text):
            calls.append(text)
            return np.ones((len(c.words(text)),384), dtype=np.float16)
        with tempfile.TemporaryDirectory() as tmp:
            first = library.Vectors(dummy, Path(tmp))
            first.get("Text")
            first.close()
            other = library.Vectors(dummy, Path(tmp))
            try:
                other.get("Text")
                other.get("Neu")
                other.memory("Frage")
                self.assertEqual(calls, ["Text","Neu","Frage"])
                self.assertEqual(other.db.execute("SELECT COUNT(*) FROM passages").fetchone()[0],2)
                other.db.execute("UPDATE passages SET digest='invalid'")
                with self.assertRaises(ValueError):
                    other.get("Neu")
            finally:
                other.close()


if __name__ == "__main__":
    unittest.main()
