import unittest

from . import retained_codes as check


class RetainedCodesTest(unittest.TestCase):
    def setUp(self):
        rows = [set() for _ in check.PORTS]
        self.target = check.PORTS.index("l")
        rows[self.target] = {0,2}
        self.memory = (set(range(12)),rows+[{0,1},{0,2}])

    def test_strict_quiet_and_tolerant_key(self):
        read = lambda field: check.discharge(self.memory,set(field))
        self.assertEqual(read([0,1,100])["quiet"]["fired"],[True,False])
        self.assertEqual(read([0,2,100])["quiet"]["fired"],[False,True])
        self.assertEqual(read(range(10))["keys"],["l"])
        self.assertEqual(read(range(11))["keys"],[])
        self.assertEqual(read([1])["keys"],[])
        self.assertEqual(read([])["quiet"]["fired"],[False,False])
        self.assertEqual(read([99])["keys"],[])

    def test_matched_input_and_previous_overlap(self):
        g = check.partition(self.memory,{0,1,3},{0,1,3,4,99},{0,1,2},self.target)
        self.assertEqual(g["common"]["total"],dict(active=2,familiar=2,excite=1,
                                                     inhibit=1,quiet_excite=2,quiet_inhibit=0))
        self.assertEqual(g["keep_only"]["total"]["inhibit"],2)
        self.assertEqual(g["keep_only"]["old"]["inhibit"],1)
        self.assertEqual(g["keep_only"]["new"]["active"],2)
        self.assertEqual(g["reset_only"]["new"]["excite"],1)
        self.assertEqual(g["reset_only"]["new"]["quiet_inhibit"],1)

    def test_repeated_input_leaves_no_spikes(self):
        codes = {0,1,99}
        p = check.discharge(self.memory,codes)
        row = dict(i=1,task=8,sent=["l"],net=dict(prediction=p,quiet=dict(p["quiet"],connected=True)))
        result = check.entry(self.memory,codes,codes,row)
        self.assertTrue(result["full"]["correct"])
        self.assertEqual(result["novel"]["keys"],[])
        self.assertEqual(result["novel"]["quiet"]["fired"],[False,False])
        row["net"]["quiet"]["connected"]=False
        with self.assertRaises(ValueError):
            check.entry(self.memory,codes,codes,row)


if __name__=="__main__":
    unittest.main()
