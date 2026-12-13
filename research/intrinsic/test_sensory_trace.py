"""H225. Local controls, including two possible causes of one measured input."""
import unittest

from .sensory_trace import Traces, projections


# H223 keep, task 23. This pattern occurs at (380,299) after Enter,
# then also at (9,89) and (9,102) in the new text. Coordinates are
# used to identify the example, never by Traces.
CODE = (0,0x0101010101FFFFFF)
OFF,ON = frozenset(),frozenset({CODE})
# Rows 88..94. Input to the single-code model, unmodified optical
# event counts, arriving copy, quiet prediction for the following step.
OBSERVED = (
    (False,97,"s",False),
    (True,247,"ret",True),
    (True,0,None,True),
    (True,0,None,True),
    (True,0,None,True),
    (True,0,None,True),
    (True,294,None,True),
)


def cause(key, external):
    """Purely external occurrence or a consequence of the key, in two possible histories."""
    return True if external else key


def replay(external, remove_copy=False):
    trace = Traces()
    states = []
    for active,events,key,quiet in OBSERVED:
        if key=="ret":
            active = cause(True,external)
        field = ON if active else OFF
        # The ablation removes only the Enter copy from the readout.
        copy = bool(key) and not (key=="ret" and remove_copy)
        ready,step = trace.transition(field,bool(events),copy)
        states.append((field,step,trace.marks.get(CODE),projections(field,ready)))
        trace.quiet = quiet
    return states


class SensoryTraceTest(unittest.TestCase):
    def test_external_coincidence_is_observationally_identical(self):
        own,external = replay(False),replay(True)
        self.assertNotEqual(cause(False,False),cause(False,True))
        self.assertEqual(own,external)
        self.assertEqual([bool(x[0]) for x in own],[r[0] for r in OBSERVED])
        self.assertEqual([x[2] for x in own],[None,0,1,2,2,2,2])
        self.assertTrue(all(x[0]==x[3]["both"] for x in own[:-1]))
        self.assertTrue(own[-1][1]["unexpected"])
        self.assertEqual(own[-1][3]["both"],OFF)
        self.assertEqual(own[-1][3]["restore"],ON)
        for external_event in (False,True):
            blind = replay(external_event,remove_copy=True)
            self.assertTrue(all(x[2] is None for x in blind))
            self.assertEqual(blind[-1][3]["both"],ON)

    def test_thresholds_in_both_directions(self):
        for old,new in ((OFF,ON),(ON,OFF)):
            for n in range(3):
                t = Traces()
                t.transition(old,False,False)
                t.transition(new,True,True)
                t.quiet = True
                for _ in range(n):
                    t.transition(new,False,False)
                ready,_ = t.transition(new,True,False)
                out = projections(new,ready)
                self.assertEqual(out["immediate"],old)
                self.assertEqual(out["one"],old if n>=1 else new)
                self.assertEqual(out["both"],old if n>=2 else new)
                self.assertEqual(out["omit"],OFF if n==2 else new)
                self.assertEqual(out["restore"],ON if n==2 else new)

    def test_confirmation_must_be_consecutive(self):
        for quiet,optical,copy in ((False,False,False),(True,False,True),(True,True,False)):
            t = Traces()
            t.transition(OFF,False,False)
            t.transition(ON,True,True)
            t.quiet = True
            t.transition(ON,False,False)
            self.assertEqual(t.marks[CODE],1)
            t.quiet = quiet
            ready,_ = t.transition(ON,optical,copy)
            self.assertEqual((ready[2],t.marks[CODE]),(OFF,0))
            t.quiet = True
            t.transition(ON,False,False)
            self.assertEqual(t.marks[CODE],1)

    def test_return_and_external_change_clear_mark_before_readout(self):
        for copy in (False,True):
            t = Traces()
            t.transition(OFF,False,False)
            t.transition(ON,True,True)
            t.quiet = True
            for _ in range(2):
                t.transition(ON,False,False)
            ready,report = t.transition(OFF,True,copy)
            self.assertFalse(any(ready))
            self.assertEqual(report["marked"],0)


if __name__=="__main__":
    unittest.main()
