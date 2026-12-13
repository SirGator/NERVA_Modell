import unittest
from . import wording_audit as w


class Questions(unittest.TestCase):
    def test_equal_length(self):
        for task in (43,44,*range(47,53)):
            self.assertEqual(len(w.lab.TASKS[task]),46)
            w.lab.instruction.validate(w.lab.TASKS[task])
        self.assertEqual(len(set(w.lab.TASKS)),53)

    def test_crossed_outcomes(self):
        for i in range(0,16,4):
            cases=w.lab.CASES["H271"][i:i+4]
            self.assertEqual(cases,w.PLAN[i:i+4])
            self.assertEqual([w.lab.desk.answer(w.PAIRS[j],w.target(q)) for j,q in cases],
                             ["y","x","y","x"])
            self.assertEqual({(j,w.target(q)) for j,q in cases},
                             {(0,38),(0,40),(1,38),(1,40)})

    def test_no_aliasing_with_indentation(self):
        for task in (42,45,46,53):
            with self.assertRaises(ValueError):
                w.target(task)
