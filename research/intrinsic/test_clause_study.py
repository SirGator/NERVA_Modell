from collections import Counter
import unittest

from observatory import instruction
from . import clause_desk as desk, clause_replay as replay, clause_study as lab


class ClauseStudy(unittest.TestCase):
    def test_position_and_alphabet(self):
        four = desk.TASKS[34:38]
        self.assertEqual(len(four),4)
        self.assertEqual([len(x) for x in four],[25]*4)
        self.assertTrue(all(Counter(t)==Counter(four[0]) for t in four))
        self.assertEqual([(t.index("copy"),t.index("wait")) for t in four],
                         [(7,20),(20,7),(20,7),(7,20)])
        self.assertEqual([t.index("Please") for t in four],[0,0,13,13])

    def test_each_prepared_once_by_keys(self):
        self.assertEqual(len({desk.name(i) for i in desk.INDICES}),8)
        for task in desk.INDICES:
            keys = [codes for codes,_ in desk.taps(task)]
            if task<30:
                self.assertEqual(keys,[])
            else:
                self.assertEqual(keys,[["alt","tab"],*instruction.keypresses(desk.TASKS[task]),
                                       ["ctrl","s"],["alt","tab"]])

    def test_all_conditions_and_handover(self):
        cases = replay.schedule()
        self.assertEqual(len(set((c.arm,c.task,c.cue) for c in cases)),96)
        self.assertEqual(Counter(c.arm for c in cases),{arm:16 for arm in lab.ARMS})
        for i,case in enumerate(cases):
            self.assertEqual(case.part,i%16)
            self.assertEqual([case.external(j) for j in range(case.count)],
                             [[case.cue],["backspace"],[],[],[],[]])
        for a,b in zip(cases[::2],cases[1::2],strict=True):
            self.assertEqual((a.arm,a.task//2,a.cue),(b.arm,b.task//2,b.cue))
            self.assertNotEqual(a.task,b.task)
        self.assertEqual(Counter(a.task%2 for a in cases[::2]),{0:24,1:24})
