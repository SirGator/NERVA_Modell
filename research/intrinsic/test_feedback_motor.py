import unittest

from . import feedback_motor as m


def obs(i,a,b):
    return dict(i=i,trial=0,role="own",copy=None,other=None,fired=[],sent=[] if a is None else [a],
                keys=dict(coupled=a,muted=b))


class FeedbackMotor(unittest.TestCase):
    def test_only_first_wrong_physical_tap(self):
        rows = [obs(0,None,"p"),obs(1,"l","x"),obs(2,None,"s"),obs(3,"l","s"),obs(4,"x","b")]
        result = m.first_error(rows,["l","s","ret"])
        self.assertEqual((result["i"],result["prefix"],result["needed"],result["correctable"]),(3,1,"s",True))
        self.assertEqual(m.first_error(rows[:3],["l","s","ret"])["status"],"incomplete")
        self.assertEqual(m.first_error(rows[:3],["l"])["status"],"exact")
        self.assertEqual(m.first_error(rows,["l"])["status"],"extra")
        rows[0]["role"] = "feedback"
        with self.assertRaises(ValueError):
            m.first_error(rows,["l"])

    def test_remaining_rank(self):
        bins = [dict(motor=[0]*29,motor_arrivals=[0]*29) for _ in range(32)]
        self.assertIsNone(m.unique_other(bins,"a"))
        bins[0]["motor"][0:3] = [1]*3
        bins[1]["motor"][0] = 1
        self.assertIsNone(m.unique_other(bins,"a"))
        bins[1]["motor_arrivals"][2] = 9
        self.assertEqual(m.unique_other(bins,"a"),"b")
        bins[0]["motor"][2] = 0
        bins[2]["motor"][2] = 1
        self.assertEqual(m.unique_other(bins,"a"),"d")
        self.assertEqual(m.unique_other(bins,"d"),"a")
