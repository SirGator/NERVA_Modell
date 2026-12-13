import unittest
from unittest.mock import patch

from . import sequence_rates as lab


class SequenceRates(unittest.TestCase):
    def test_strictly_open_loop(self):
        for rows in ([],[dict(executed=["s"])],[dict(executed=[],sent=["p"]),dict(executed=[])]):
            with self.assertRaises(ValueError):
                lab.explore(None,None,rows)

    def test_phase_and_count(self):
        ticks = [dict(motor=[int(t in (4,9)),int(t==2),0]) for t in range(32)]
        self.assertEqual(lab.rank(ticks,0,9),(2,-4,9))
        self.assertEqual(lab.rank(ticks,1,7),(1,-2,7))
        self.assertEqual(lab.rank(ticks,2,900),(0,0,900))

    def test_shared_and_independent_changes(self):
        off,a,b = (0,0,0),(1,-2,5),(2,-3,7)
        opts = [[off,a],[off,b]]
        self.assertEqual(lab.shared(opts),[None,"d"])
        self.assertEqual(lab.singly(opts,[0,0]),[[None,"a"],[None,"d"]])
        self.assertEqual(lab.singly(opts,[1,1]),[["d","d"],["a","d"]])

    def test_prefix_order_and_all_29_ports(self):
        ports = len(lab.PORTS)
        def bins(word):
            return [dict(motor=[int(j==0 and word==19)]+[0]*(ports-1),current=[0]*ports,
                         motor_arrivals=[0]*ports,relay=[word]*ports) for j in range(32)]
        def grow(prefix,exe,row):
            for i in (0,1):
                yield 2*prefix+i,bins(2*prefix+i)
        # 10011 in binary. All ports use that observed history in this fixture.
        rows = [dict(executed=[],sent=[],net=dict(keys=["a"] if j==4 else [],bins=bins(19>>(4-j)),
                local=dict(fired=[]),dendritic=dict(current=[-d]*ports)))
                for j,d in enumerate((1,0,0,1,1))]
        with patch.object(lab,"extend",grow):
            x = lab.explore(0,None,rows)
            self.assertEqual(x["profiles"],[19]*29)
            self.assertEqual(x["all"]["total"],2**145)
            self.assertEqual(x["all"]["winners"],[2**140]+[0]*28)
            rows[2]["net"]["bins"][17]["current"][15] = 2
            with self.assertRaises(ValueError):
                lab.explore(0,None,rows)
