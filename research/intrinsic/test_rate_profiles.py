from itertools import product
import random
import unittest

from . import rate_profiles as rates


class RateProfiles(unittest.TestCase):
    def test_compare_to_full_enumeration(self):
        rng = random.Random(71)
        ranks = [(0,0,9),(0,0,7),(1,-2,7),(1,-2,9),(1,-1,6),(2,-9,4)]
        for _ in range(120):
            options = [rng.choices(ranks,k=rng.randint(1,5)) for _ in range(rng.randint(1,5))]
            expected = dict(total=0,quiet=0,ties=0,winners=[0]*len(options))
            for choice in product(*options):
                expected["total"] += 1
                best = max(choice)
                if not best[0]:
                    expected["quiet"] += 1
                elif choice.count(best)>1:
                    expected["ties"] += 1
                else:
                    expected["winners"][choice.index(best)] += 1
            self.assertEqual(rates.distribution(options),expected)

    def test_exact_large_counts(self):
        choices = [[(0,0,1)]*8 for _ in range(29)]
        choices[-1] = [(1,-2,3)]*4
        stats = rates.distribution(choices)
        self.assertEqual(stats["total"],2**86)
        self.assertEqual(stats["winners"][-1],stats["total"])
        choices[0] = [(1,-2,3)]*5+[(1,-2,4)]*3
        stats = rates.distribution(choices)
        self.assertEqual(stats["ties"],5*2**83)
        self.assertEqual(stats["winners"][0],3*2**83)

    def test_decoder(self):
        self.assertIsNone(rates.decide([(0,0,1),(0,0,2)]))
        self.assertIsNone(rates.decide([(1,-1,1)]*2))
        for second in ((2,-2,0),(1,0,0),(1,-1,2)):
            self.assertEqual(rates.decide([(1,-1,1),second]),rates.k.PORTS[1])
