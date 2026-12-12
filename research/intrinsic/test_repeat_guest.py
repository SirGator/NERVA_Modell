from collections import Counter
import unittest

from . import repeat_guest as g


class RepeatGuest(unittest.TestCase):
    def test_schedule(self):
        cases = list(g.schedule())
        self.assertEqual(len(cases),16)
        self.assertEqual(len({(c.arm,c.task,c.cue) for c in cases}),16)
        self.assertEqual({c.task for c in cases},{34,35,36,37})
        self.assertEqual({c.arm for c in cases},{"frozen","learn"})
        self.assertEqual({c.cue for c in cases},{"w","x"})
        self.assertEqual(Counter((c.task,c.cue) for c in cases[::2]),
                         Counter((t,k) for t in range(34,38) for k in "wx"))
        for j,c in enumerate(cases):
            self.assertEqual(c.part,j%8)
            self.assertEqual(c.count,6)
            self.assertEqual([c.external(i) for i in range(6)],[[c.cue],["backspace"],[],[],[],[]])

    def test_continuation(self):
        self.assertEqual(g.TICK,30768)
        study = {"artifacts":{"train/states/frozen-0.nvm":"digest"}}
        self.assertEqual(g.origin(None,study,"tests","frozen")[1:],("digest",30768,[],"hold"))
        with self.assertRaises(ValueError):
            g.origin(None,study,"train","frozen")
