import unittest

from .dose import ARMS, BASES, demonstrations, practice, units


class DoseTests(unittest.TestCase):
    def test_only_the_plastic_checkpoint_has_a_successor(self):
        plan = list(units())
        self.assertEqual(len(plan),16)
        self.assertEqual(len(set(ARMS)),8)
        previous = {base+"-12" for base in BASES}
        for j,arm in enumerate(ARMS):
            learn,test = plan[2*j:2*j+2]
            self.assertEqual(test,(arm,"immediate","blind",12,arm,None))
            base,total = arm.split("-")
            self.assertEqual(learn,(arm,"training","lesson",12,f"{base}-{int(total)-12}",arm))
            self.assertIn(learn[4],previous)
            self.assertNotIn(arm,previous)
            previous.add(arm)
            examples = []
            practice(arm,12,lambda j,c,d:examples.append(c))
            self.assertEqual(examples,demonstrations(arm))
            self.assertEqual(examples,(["xx","x"] if arm.startswith("y") else ["x","xx"])*6)
        with self.assertRaises(ValueError):
            demonstrations("y600-24")
