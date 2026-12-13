"""Tests for the German sentence protocol and for context-frequency stratification."""
from pathlib import Path
import unittest
from . import tutor, reading, novelty
from .reading_audit import prefixes

HERE = Path(__file__).parent


class TutorTest(unittest.TestCase):
    def test_alignment_preserves_words_and_reuses_question(self):
        pattern = tutor.align([(("Wo","ist","Eva"),("Eva","ist","in","Ulm")),
                               (("Wo","ist","René"),("René","ist","in","Wien"))])
        self.assertEqual(pattern,[2,"ist","in",None])
        self.assertEqual(tutor.render(pattern,("Wo","ist","Inès"),"Bonn"),"Inès ist in Bonn.")
        self.assertIsNone(tutor.render(pattern,("Wo","ist","Juri"),None))

    def test_reject_underdetermined_output(self):
        for examples in [
            [(("A",),("B",))],
            [(("A",),("B",)),(("C",),("B",))],
            [(("A",),("B","X")),(("C",),("D","Y"))],
            [(("A","A"),("A","X")),(("B","B"),("B","Y"))],
        ]:
            with self.assertRaises(ValueError):
                tutor.align(examples)

    def test_unicode_and_word_boundaries(self):
        self.assertEqual(tutor.words("Zu\u0308rich.","."),("Zürich",))
        self.assertEqual(tutor.words("Wo ist Noé?","?"),("Wo","ist","Noé"))
        for bad in ("A? B.", "A1.", "", "A?"):
            with self.assertRaises(ValueError):
                tutor.words(bad,".")

    def test_instruction_contains_no_evaluation_answers(self):
        data = (HERE/"unterricht.txt").read_text()
        lessons = tutor.lessons(data.splitlines())
        self.assertEqual([sum(q for q,_,_ in episode) for episode in lessons],[6,6])
        for token in ("Noah","Lea","Köln","Lübeck","München","Hagen","Schlüssel"):
            self.assertNotIn(token,data)

    def test_earlier_questions_and_answers_excluded_from_duplicate_keys(self):
        base = [(False,("Lea","visits","Dale"),None),(True,("Find","Lea"),"Dale")]
        other = [(False,("Noah","visits","Lyon"),None),(True,("Find","Noah"),"Lyon")]
        grammar = reading.syntax([base,other])
        a,b = list(prefixes([base,other],grammar))
        self.assertNotEqual(a[0],b[0])
        self.assertEqual(a[1],b[1])
        self.assertEqual(list(prefixes([base+[base[-1]]],grammar)),[a,a])

    def test_context_matching_uses_only_preceding_bytes(self):
        gates = [0.]*(32*9*11)
        report = novelty.calculate(b"a"*12,b"a"*10+b"b",gates,2)
        self.assertEqual(report["ten"]["count"],1)
        self.assertEqual(report["ten"]["exact_next_seen"],0)
        self.assertEqual(report["total"]["count"],11)


if __name__=="__main__":
    unittest.main()
