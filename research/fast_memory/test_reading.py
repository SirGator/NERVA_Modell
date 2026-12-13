"""Small independent examples for the question-answer protocol."""
import unittest
from . import reader, reading


class ReadingTest(unittest.TestCase):
    def setUp(self):
        self.grammar = [
            [("*","visits","*"), ("*","takes","*"), ("*","leaves","*")],
            [("Spot","*"), ("Past","*","in","*")],
        ]
        self.lines = ["Uma visits Fjord.", "Uma takes Fox.", "Uma visits Isle.",
                      "Uma leaves Fox.", "Uma visits Lake.", "Spot Fox?", "Past Fox in Isle?", "Spot Uma?"]
        self.program = dict(actions=[0,1,3], queries=[0,2])

    def test_trace_distinguishes_carrier_and_snapshot(self):
        events, names, _ = reader.compile_story(self.lines,self.grammar)
        out = reading.replay(events,self.program)
        self.assertEqual([tokens[i] for i,tokens in zip(out,names,strict=True)],["Isle","Fjord","Lake"])
        self.assertIsNone(reading.replay(events,self.program,"no_history")[1])

    def test_unknown_questions_are_rejected_in_demo(self):
        with self.assertRaises(ValueError):
            reader.compile_story(["Uma visits Fjord.", "Why?"],self.grammar)
        with self.assertRaises(ValueError):
            reader.compile_story(["Uma visits Fjord. Spot Uma?"],self.grammar)
        with self.assertRaises(ValueError):
            reader.compile_story(["Uma visits Fjord."],self.grammar)

    def test_variable_mask_learned_and_answers_not_sent(self):
        story = [(False,("Ivy","visits","Glen"),None),(True,("Spot","Ivy"),"Glen")]
        other = [(False,("Lex","visits","Quay"),None),(True,("Spot","Lex"),"Quay")]
        grammar = reading.syntax([story,other])
        self.assertEqual(grammar,[[("*","visits","*")],[("Spot","*")]])
        original, targets, _ = reading.encode([story],grammar)
        edited = [story[0],(True,("Spot","Ivy"),"Outside")]
        changed, labels, _ = reading.encode([edited],grammar)
        self.assertEqual(original,changed)
        self.assertEqual((targets,labels),([1],[-1]))
        renamed, y, vocab = reading.encode(reading.rename([story],grammar),grammar)
        self.assertEqual((renamed,y),(original,targets))
        self.assertTrue(all(word not in ("Ivy","Glen") for word in vocab[0]))

    def test_cycles_and_unknown_queries_are_silent(self):
        cases = ["Uma visits Lake.", "Lake visits Uma.", "Spot Lake?"]
        events, _, _ = reader.compile_story(cases,self.grammar)
        self.assertEqual(reading.replay(events,self.program),[None])
        events[0][-1]["kind"] = reading.SKIP
        self.assertEqual(reading.replay(events,self.program),[None])

    def test_slot_limit_and_missing_literal(self):
        with self.assertRaises(ValueError):
            reader.compile_story([f"Uma takes {chr(65+i)}." for i in range(16)]+["Spot Uma?"],self.grammar)
        self.assertEqual(reading.match(self.grammar[0],("Uma","saw","Lake")),(reading.SKIP,[]))
        self.assertEqual(reading.match([("*","a"),("b","*")],("b","a")),(reading.SKIP,[]))


if __name__=="__main__":
    unittest.main()
