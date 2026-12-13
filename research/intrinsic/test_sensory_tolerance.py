import json
import unittest
from . import sensory_tolerance as s, tolerance_audit as audit, tolerance_control as control
from .test_regional_choice import net


def raw(n=5,ports=(0,)):
    return dict(active=n+2,familiar=4,excite=[2]*s.N,fired=list(ports))


class Tolerance(unittest.TestCase):
    def test_only_next_matching_effect(self):
        m=s.initial()
        self.assertEqual(s.observe(m,raw(),[0]),[])
        self.assertEqual(s.observe(m,raw(6,(1,)),[1]),[])
        self.assertEqual(s.observe(m,raw(7,()),[0,1]),[1])
        self.assertEqual(s.observe(m,raw(),[1]),[])
        self.assertEqual(m["largest"][:2],[[],[6]])
        self.assertEqual(s.restrict(raw(99,(0,1)),s.bounds(m),0)[0],[0,1])

    def test_multiplicity_and_restart_with_pending(self):
        m=s.initial()
        for d in (6,3,7):
            s.observe(m,raw(d),[0])
        copy=json.loads(json.dumps(m))
        for state in (copy,m):
            s.observe(state,raw(7),[0])
            self.assertEqual(s.bounds(state)[0][0],6)
            s.observe(state,raw(1),[0])
            self.assertEqual(s.bounds(state)[0][0],7)
            self.assertEqual(state["seen"][0],4)
        self.assertEqual(copy,m)

    def test_local_inclusive_limit_and_controls(self):
        m=s.initial()
        for d in (4,5,8):
            s.observe(m,raw(d),[0])
        limits=s.bounds(m)
        self.assertEqual(s.restrict(raw(4),limits,0)[0],[0])
        for mode,expected in enumerate(([1],[0,1],[0,1])):
            self.assertEqual(s.restrict(raw(5,(0,1)),limits,mode)[0],expected)
        with self.assertRaises(ValueError):
            s.restrict(raw(),limits,3)

    def test_competing_route_survives(self):
        m=s.initial()
        for _ in range(3):
            s.observe(m,raw(1,(0,1)),[0,1])
        n=net()
        n["prediction"]=raw(5,(0,1))
        n["quiet"]["connected"]=False
        n["binding"]=dict(fired=[],quiet=False)
        (ports,quiet),evidence,allowed=control.filter_prediction(n,s.bounds(m),0)
        self.assertFalse(quiet)
        self.assertEqual(allowed,[])
        self.assertEqual(evidence["blocked"],[0,1])
        self.assertEqual(ports,(1,2,3))

    def test_crossed_balance(self):
        self.assertEqual(set(audit.PLAN),{(i,q) for i in range(8) for q in (49,50)})
        for start in (0,4):
            self.assertEqual({(a[-1],b[0].lower()) for a,b in audit.PAIRS[start:start+4]},
                             {(x,y) for x in "xy" for y in "xy"})
        for q in (49,50):
            self.assertEqual(sum(v==q for i,(_,v) in enumerate(audit.PLAN) if i%2==0),4)

    def test_short_prefix_needs_divergence(self):
        a,b=dict(sent=["x"]),dict(sent=[])
        self.assertEqual(control.event_end([a],[b,b]),0)
        self.assertIsNone(control.event_end([a,b],[a,b]))
        with self.assertRaises(ValueError):
            control.event_end([a],[a,b])
