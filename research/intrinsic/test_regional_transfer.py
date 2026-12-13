import unittest
from .regional_transfer import result, selective, eye


class Evidence(unittest.TestCase):
    def setUp(self):
        self.ref=[dict(sent=["x"] if i==9 else [],inhibition=False) for i in range(17)]

    def test_retention_needs_original_success(self):
        self.assertFalse(result(self.ref,self.ref,"x",False)["retained"])
        self.assertTrue(result(self.ref,self.ref,"x",True)["retained"])

    def test_early_interruption(self):
        trace=self.ref[:6]+[dict(self.ref[6],inhibition=True)]
        r=result(trace,self.ref,"x",True)
        self.assertEqual((r["stop"],r["early"],r["first"],r["retained"]),(6,True,False,False))

    def test_final_difference(self):
        trace=self.ref[:-1]+[dict(self.ref[-1],sent=["a"])]
        r=result(trace,self.ref,"x",True)
        self.assertTrue(r["first"])
        self.assertFalse(r["retained"])
        self.assertEqual(r["stop"],16)

    def test_invalid_prefix(self):
        with self.assertRaises(ValueError):
            result(self.ref[:-1],self.ref,"x",True)
        with self.assertRaises(ValueError):
            result([dict(self.ref[0],inhibition=True)]+self.ref[1:],self.ref,"x",True)

    def test_all_controls(self):
        case=dict.fromkeys(eye.MODES,True)
        self.assertEqual(selective(dict(case,cut=False)),"specific")
        self.assertEqual(selective(dict(case,cut=False,matched=False)),"other")
        self.assertEqual(selective(dict(case,joined=False)),"absent")
        self.assertEqual(selective(dict(dict.fromkeys(eye.MODES,False),joined=True,cut=True)),"reverse")
        del case["degree3"]
        with self.assertRaises(ValueError):
            selective(case)
