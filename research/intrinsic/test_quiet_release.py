from copy import deepcopy
from hashlib import sha256
import unittest
from unittest.mock import patch

from . import quiet_release as check


class ReleaseTest(unittest.TestCase):
    def test_last_after_not_last_input_and_same_copy_in_each_fork(self):
        for task in check.lab.TASKS:
            for pending in ([],["s"],["ret"]):
                last = dict(arm="local",slot=8,role="own",task=task,image="old",after="latest",
                            sent=pending,executed=["w"],net={"keys":pending})
                partner = dict(arm="local",role="preview",slot=0,task=task^1,image="empty",
                               sensor="filtered",executed=[],sent=[])
                self.assertEqual(check.inputs(last,partner,pending),
                                 (("local","latest",pending),("open","latest",pending),("local","empty",pending)))
                for bad in (dict(partner,task=task),dict(partner,slot=1),dict(partner,arm="shifted")):
                    with self.assertRaises(ValueError):
                        check.inputs(last,bad,pending)
                with self.assertRaises(ValueError):
                    check.inputs(last,partner,["x"])

    def test_filter_once(self):
        rgb = bytes([0,4,5,9,10,255])
        with patch.object(check,"pixels",return_value=rgb):
            data,digest = check.frame(None,"frame")
        self.assertEqual(data,bytes([0,0,1,1,2,51]))
        self.assertEqual(digest,sha256(b"1280,800:"+data).hexdigest())

    def test_silence_tie_and_choice(self):
        for active,reason in (([], "silent"),(["l","p"],"tie"),(["l"],"choice")):
            hits = [int(k in active) for k in check.PORTS]
            bins = [dict(copy=[k=="ret" and i==0 for k in check.PORTS],
                         motor=hits if i==4 else [0]*29, motor_arrivals=[1]*29,
                         relay=[0]*29,inhibition=1,increase=0,decrease=0,movement=0)
                    for i in range(check.TICKS)]
            net = dict(bins=bins, keys=active if len(active)==1 else [], motor=hits,
                       prediction=dict(relay=[]),local={},quiet=dict(connected=True))
            result = check.outcome(net,["ret"])
            self.assertEqual((result["reason"],result["impulses"],result["inhibited_ticks"]),
                             (reason,len(active),32))
            with self.assertRaises(ValueError):
                check.outcome(net,[])

    def test_counterfactual_requires_identical_upstream_inputs(self):
        tick = dict(relay=[0],core=[0],traffic=[0],motor_arrivals=[1],copy=[False],signature=["x"])
        control = dict(quiet={"connected":False},keys=["a"],motor=[1],local={},prediction={},
                       visual_trace=[],bins=[tick])
        local = deepcopy(control)
        local.update(quiet={"connected":True},keys=[],motor=[0])
        self.assertTrue(check.compare(local,control)["suppressed"])
        self.assertFalse(check.compare(control,control)["suppressed"])
        with self.assertRaises(ValueError):
            check.compare(dict(local,quiet=control["quiet"]),control)
        local["bins"][0]["motor_arrivals"][0] += 1
        with self.assertRaises(ValueError):
            check.compare(local,control)


if __name__=="__main__":
    unittest.main()
