"""Corpus and metric contracts, runnable without training dependencies."""
from dataclasses import fields
import unittest

from . import corpus as c, measure


class TextTests(unittest.TestCase):
    def test_blind_schema(self):
        self.assertEqual([x.name for x in fields(c.Input)],["context","question"])
        with self.assertRaises(TypeError):
            c.Input(context="x",question="y",answer="x")

    def test_offsets_preserve_original(self):
        text = "Über Café\r\nElbe_4 in Zürich — 12,5 km."
        words = c.words(text)
        self.assertEqual([w for w,_,_ in words],
                         ["Über","Café","Elbe","_","4","in","Zürich","—","12",",","5","km","."])
        for word,a,b in words:
            self.assertEqual(word,text[a:b])

    def test_passages_of_an_article_stay_together(self):
        self.assertEqual(c.partition("Lexikon\nGruppe 1"),c.partition("LEXIKON\nGruppe 2"))

    def test_metric_uses_word_multiplicities(self):
        targets = (("Irrelevant",0),("eins eins zwei",0))
        result = measure.credit("eins zwei zwei",targets)
        self.assertAlmostEqual(result["f1"],2/3)
        self.assertEqual(result["exact"],0)

    def test_punctuation_and_verbatim_are_distinct(self):
        score = measure.credit("NORDEN!",(("Norden",0),))
        self.assertEqual(score,dict(f1=1.,exact=1,verbatim=0))

    def test_alternate_answer(self):
        self.assertEqual(measure.credit("rot",(("blau",0),("rot",2)))["verbatim"],1)

    def test_unrelated_span(self):
        self.assertEqual(measure.credit("blau",(("gelb",0),))["f1"],0.)

    def test_ascii_normalization(self):
        self.assertEqual(measure.normalize("The Apple.  an a Der Apfel!"),"apple der apfel")
