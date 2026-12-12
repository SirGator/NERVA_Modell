import unittest
from . import cue_timing as timing


class Timing(unittest.TestCase):
    def test_select(self):
        own,other = (dict(net={"dendritic":{"current":[v]*29}}) for v in (123,-456))
        for mode,expected in (("pair",(123,-456)),("rate",(0,-1))):
            for bit in (0,1):
                self.assertEqual(timing.currents(mode,bit,own,other),[expected[bit]]*29)

    def test_arrival(self):
        for profile,value in (("slow",40209),("fast",1041)):
            for before in (0,500,65536):
                state = before
                for j in range(32):
                    _,state = timing.tail_motor.advance(state,False,j==0,profile)
                for after in ("slow","fast"):
                    used,_ = timing.tail_motor.advance(state,False,False,after)
                    self.assertEqual(used,value)

    def test_denominators(self):
        samples = []
        for original,alternative in [(None,"w"),("w",None),("w","w")]:
            values = {f"{i:03b}":dict(keys=[None,None,alternative if i&2 else original],
                                      charges=[0,0,1041]) for i in range(8)}
            samples.append(dict(cue="w",original=original,alternative=alternative,pair=values))
        samples[-1]["pair"]["111"]["keys"][2] = None
        report = timing.totals(samples,"pair")
        self.assertEqual(report["001"]["changed"],0)
        self.assertEqual(report["010"]["recovered"],2)
        self.assertEqual(report["111"]["disrupted"],1)
        self.assertEqual(report["111"]["changed"],3)
