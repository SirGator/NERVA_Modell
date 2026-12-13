"""The fixed H210 trajectory is predictive only up to the first free change."""
from copy import deepcopy
import unittest

from .evidence_audit import predicted


class PrefixTest(unittest.TestCase):
    def setUp(self):
        self.old = [dict(i=i, role=role, image="same", sensor="same", executed=[],
                         net=dict(keys=["r"], local=dict(fired=[])),
                         sent=["r"] if role=="own" else [])
                    for i,role in enumerate(("observe","own","own","own"))]
        self.new = deepcopy(self.old)
        self.replay = [dict(i=r["i"], actual=["r"], free=r["role"]=="own",
                            alternate=["r"], new_fired=[]) for r in self.old]

    def compare(self):
        return predicted(self.old,self.new,self.replay)

    def test_blocked_proposal_then_free_change(self):
        for i in [0,2]:
            self.new[i]["net"]["keys"] = self.replay[i]["alternate"] = ["l"]
            self.new[i]["net"]["local"]["fired"] = self.replay[i]["new_fired"] = [11]
        self.new[2]["sent"] = ["l"]
        self.new[3]["net"]["keys"] = ["a"]
        self.assertEqual(self.compare(),dict(inputs=3,proposals=3,matches=2,
                         changed=dict(i=2,old=["r"],new=["l"]),first_unmatched=None))

    def test_stop_before_different_input(self):
        for key in ("image","sensor","executed"):
            with self.subTest(key=key):
                self.new = deepcopy(self.old)
                self.new[1][key] = ["a"] if key=="executed" else "different"
                self.new[1]["sent"] = []
                self.new[1]["net"]["keys"] = []
                self.assertEqual(self.compare(),dict(inputs=1,proposals=1,matches=1,
                                 changed=None,first_unmatched=1))

    def test_refuse_wrong_prediction_or_schedule(self):
        self.assertEqual(self.compare()["matches"],4)
        for key,value in (("actual",[]),("free",True),("alternate",[]),("new_fired",[11])):
            with self.subTest(key=key):
                original = self.replay[0][key]
                self.replay[0][key] = value
                with self.assertRaises(ValueError):
                    self.compare()
                self.replay[0][key] = original


if __name__ == "__main__":
    unittest.main()
