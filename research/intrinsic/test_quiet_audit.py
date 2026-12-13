"""Control the direction, time and limits of an H220 comparison."""
from collections import Counter
import unittest

from . import quiet_audit as audit
from .quiet_study import respond


def rows(arm):
    group = []
    for j in range(9):
        q = respond(3,[3,1] if j==3 else [2,0],arm,[0]*4)
        b = dict(inhibition=int(q["connected"]),relay=[],core=[],traffic=[],motor_arrivals=[],copy=[])
        keys = ["e"] if j and not q["connected"] else []
        net = dict(prediction={},local={},quiet=q,bins=[b],motor=[len(keys)],keys=keys)
        group.append(dict(slot=j,task=12,sensor=j,image=j,executed=[],net=net,sent=keys))
    return group


class QuietAudit(unittest.TestCase):
    def test_strict_rules_and_routing(self):
        for arm in ("teach","open","local","shifted"):
            self.assertFalse(respond(0,[0,0],arm,[0]*4)["connected"])
            self.assertFalse(respond(10,[9,9],arm,[0]*4)["connected"])
            for index,count in enumerate(([2,1],[1,2])):
                q = respond(2,count,arm,[0]*4)
                self.assertEqual(q["connected"],arm==("local","shifted")[index])

    def test_all_ticks_checked(self):
        seen = Counter(a=2,b=2,c=1)
        counters = [Counter(a=2,b=2),Counter(b=1)]
        m = dict(quiet=respond(2,[2,0],"local",[0]*4),bins=[dict(inhibition=1) for _ in range(32)])
        audit.verify_quiet(m,["a","b","c"],"local",seen,counters)
        m["bins"][-1]["inhibition"]=0
        with self.assertRaises(ValueError):
            audit.verify_quiet(m,["a","b","c"],"local",seen,counters)

    def test_ends_at_first_action_change(self):
        x,y = rows("open"),rows("local")
        y[4]["image"] = -1
        self.assertEqual(audit.compare(x,y),dict(reason="choice",slot=3,first_inhibition=3,
                                                 reference=["e"],actual=[],impulses=[1,0]))
        y[3]["sensor"] = -1
        self.assertEqual(audit.compare(x,y),dict(reason="input",slot=3,first_inhibition=None))

    def test_upstream_change_invalidates_comparison(self):
        x,y = rows("open"),rows("local")
        y[3]["net"]["bins"][0]["core"] = [5]
        with self.assertRaises(ValueError):
            audit.compare(x,y)
        y = rows("local")
        y[1]["net"]["motor"] = [7]
        with self.assertRaises(ValueError):
            audit.compare(x,y)


if __name__=="__main__":
    unittest.main()
