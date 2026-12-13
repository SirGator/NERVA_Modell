"""Protocol checks, including controls on sensory leakage and memorization."""
import os
from pathlib import Path
import unittest

from . import demo, experiment as e, exploration, focus, noise, score, specialization, transfer


class Protocol(unittest.TestCase):
    def test_seed_separation(self):
        blocks = [e.SEEDS,specialization.SEEDS,transfer.SEEDS,focus.SEEDS,noise.SEEDS,exploration.SEEDS]
        self.assertEqual(len(set().union(*blocks)),192)

    def test_teaching_omits_both_unseen_values(self):
        lesson = dict(cue=[2,4,0,6],earlier=0,later=1)
        result = exploration.reveal([lesson],[1]*8)
        self.assertEqual(result,[dict(context=2,value=0,earlier=0,later=1)])
        self.assertEqual(result,exploration.reveal([dict(lesson,cue=[2,7,0,3])],[1]*8))

    def test_noise_and_switch_share_the_same_prefix(self):
        data, targets = e.make(6231)
        self.assertEqual(len(set(data["probes"])),128)
        self.assertEqual([len(x) for x in data["blocks"]],[384,96,96,64,64,128])
        for observations in data["blocks"][1:3]:
            for entry in observations:
                i = data["probes"].index(entry["cue"])
                self.assertEqual(entry["later"],targets[i] ^ int(i<96))

    def test_channels(self):
        for k in range(5):
            a = score.channels("coincidence",[0]*4)
            b = score.channels("coincidence",[0]*k+[1]*(4-k))
            self.assertEqual(len(set(a)&set(b)),k+k*(k-1)//2)

    def test_same_scenes_and_balanced_transfer(self):
        a,ya = transfer.make(6666,"single")
        b,yb = transfer.make(6666,"xor")
        self.assertEqual(a["probes"],b["probes"])
        self.assertEqual(len(set(a["probes"])),128)
        self.assertEqual(sum(ya),32)
        self.assertEqual(sum(x!=y for x,y in zip(ya,yb,strict=True)),32)

    def test_controlled_corruption(self):
        data,_,_ = focus.environment(6790)
        old = sum(data["blocks"],[])
        for flips in noise.FLIPS:
            rows, = noise.distort(data,6790,flips)["blocks"]
            self.assertEqual(sum(x!=y for x,y in zip(old,rows,strict=True)),flips*16)
            for i in range(8):
                self.assertEqual(sum(x["later"] for x in rows if x["cue"][0]==i),16)

    def test_invisible_value_does_not_change_the_observation(self):
        self.assertEqual(focus.expose([[0,1,2,3]],[1]),focus.expose([[0,7,2,0]],[1]))
        self.assertEqual(focus.expose([[2,6,7,1]],[0])[0]["fields"],[6,None,None])


@unittest.skipUnless(os.environ.get("PASSAGE_BINARY"),"set PASSAGE_BINARY to run native probes")
class Runtime(unittest.TestCase):
    def setUp(self):
        self.binary = Path(os.environ["PASSAGE_BINARY"])

    def test_one_round_ties(self):
        training,_,_ = focus.environment(6801)
        rows = focus.call(self.binary,"plastic",dict(**training,rate="fast_pairs"))
        first = focus.plan(self.binary,rows["blocks"][0]["weights"])
        self.assertTrue(all(len(set(pots))==1 for pots in first["potentials"]))

    def test_single_cue_delay_and_reversal(self):
        data = demo.simulate(self.binary,"AAAABBBBBB","coincidence",2)
        def reverse_at(key):
            return next((i for i,b in enumerate(data[key]["blocks"],1)
                         if b["potentials"][0][1] > b["potentials"][0][0]),None)
        self.assertEqual([reverse_at(key) for key in e.RATES],[7,8,None,9])

    def test_persistent_session_limits_the_field_budget(self):
        rounds,_ = focus.scenes_by_round(7022,10)
        states,lessons = exploration.interact(self.binary,"visits",rounds[:-1])
        self.assertEqual(states[-1]["visits"],[[3,3,3]]*8)
        self.assertEqual(sum(map(len,lessons)),576)
