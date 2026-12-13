"""E15. Isolate deferred updates, new contacts, readout timing and signed paths."""
import math
import unittest

from . import fork_memory as memory
from .command_audit import f32, update
from .field_audit import COPY, EXTRA, Plasticity, motor
from .marker_compare import copy_state
from .transfer_audit import WINDOW


def history(n=38):
    rows = []
    for i in range(1,n+1):
        p = 0 if i%2 else 1
        start = (i-1)*WINDOW+1
        rows.append(dict(sent="ad"[p],example="ad"[p],net=dict(
            start=start,end=i*WINDOW,choice=p,spikes=[[start+720,COPY+p]])))
    return rows


def empty_state(n):
    state = Plasticity()
    state.end = n*WINDOW
    return state


def apply(before,rows,pulses,*,up=0,down=0,formed=0,movement=0.):
    net = rows[-1]["net"]
    net["spikes"] = sorted(net["spikes"]+[[net["start"]+t,s] for t,s in pulses])
    net.update(increase=up,decrease=down,formed=formed,removed=0,movement=movement)
    after = copy_state(before)
    after.advance(net)
    return after


class MemoryTest(unittest.TestCase):
    def test_old_fifth_and_same_window_are_separate(self):
        rows = history()
        before = empty_state(37)
        old = f32(.5)
        before.edges = {(1,0):old,(1,1):old,(EXTRA,1):old}
        cue = rows[-2]["net"]["start"]+300
        before.pending = {(1,0):(cue,True),(1,1):(cue,False),
                          (EXTRA,1):(rows[-3]["net"]["start"]+610,True)}
        high,low = update(old,True),update(old,False)
        steps = [(old,high),(old,low),(old,high),(high,update(high,False)),(low,update(low,True))]
        after = apply(before,rows,[(300,1),(310,EXTRA),(8000,1)],up=3,down=2,
                      movement=sum(abs(f32(x-y)) for x,y in steps))
        events,new = memory.updates(before,after,rows,"ad",set())
        self.assertEqual(new,set())
        self.assertEqual([(t.key,t.group) for t in events[1]],
                         [("a","6.fifth.up"),("a","6.within.down"),
                          ("d","6.fifth.down"),("d","6.within.up")])
        self.assertEqual(events[EXTRA][0],memory.Change("d",high-old,"6.older.up","example","cue",False))
        self.assertEqual(events[1][1].trigger,"effect")
        self.assertEqual(memory.earlier_effect([events]),{(EXTRA,"d"):high-old})
        with self.assertRaises(ValueError):
            memory.earlier_effect([events,events])
        before.pending[1,0] = cue,False
        with self.assertRaises(ValueError):
            memory.updates(before,after,rows,"ad",set())

    def test_new_contact_starts_at_zero_and_can_change_at_a_later_repeat(self):
        rows = history(37)
        before = empty_state(36)
        pulses = [(300,42),(8000,42)]
        fifth = apply(before,rows,pulses,formed=1)
        changes,born = memory.updates(before,fifth,rows,"ad",set())
        self.assertEqual((dict(changes),born,fifth.edges),({},{(42,0)},{(42,0):0.}))
        self.assertEqual(fifth.pending[42,0],(rows[-1]["net"]["start"]+8000,False))
        rows.append(history()[-1])
        final = rows[-1]
        final["sent"] = final["example"] = "a"
        final["net"].update(choice=0,spikes=[[final["net"]["start"]+720,COPY]])
        sixth = apply(fifth,rows,pulses,up=1,movement=update(0.,True))
        events,new = memory.updates(fifth,sixth,rows,"ad",born)
        self.assertFalse(new)
        self.assertEqual(events[42],[memory.Change("a",update(0.,True),"6.within.up","cue","effect",True)])
        sixth.edges[42,0] = 0.
        with self.assertRaises(ValueError):
            memory.updates(fifth,sixth,rows,"ad",born)

    def test_arrival_carries_old_weight(self):
        rows = history()
        rows[-1]["net"].update(choice=None,spikes=[])
        rows[-1]["sent"] = None
        before = empty_state(37)
        before.edges[EXTRA,0] = .25
        before.pending[EXTRA,0] = (rows[-2]["net"]["start"]+610,True)
        after = apply(before,rows,[(610,EXTRA)],up=1,movement=update(.25,True)-.25)
        row = dict(rows[-1],i=38,phase="lesson")
        row["net"]["drive"] = [.25,0.]
        self.assertEqual(motor(row,before.edges,[]),[])
        with self.assertRaises(ValueError):
            motor(row,after.edges,[])
        self.assertEqual(memory.early(row),[(610,EXTRA)])
        row["net"]["spikes"].append([row["net"]["start"]+310,EXTRA])
        with self.assertRaises(ValueError):
            memory.early(row)

    def test_reversed_layout_real_partition_and_rounding(self):
        before = memory.physical(dict(net=dict(drive=[.25,.5]),sent="a"),"da")
        decay = math.exp(-1.)
        after = memory.physical(dict(net=dict(drive=[f32(.25+decay),.5]),sent="d"),"da")
        events = {EXTRA:[memory.Change("d",1.,"6.fifth.up","cue","cue",False)]}
        components = memory.terms([(310,EXTRA)],events,before,after)
        out = memory.difference(before,after,[(1,components)])
        self.assertEqual(out["parts"]["6.fifth.up"],decay)
        self.assertEqual(out["cuts"]["fifth_up.cue.cue.field"],decay)
        self.assertAlmostEqual(out["delta"],decay+out["rounding"])
        self.assertTrue(out["fifth_dominates"])
        self.assertEqual(out["transition"],"ad")
        with self.assertRaises(ValueError):
            memory.terms([(300,1)],events,before,after)

    def test_prefix_cancellation_and_signed_order(self):
        self.assertEqual(memory.route("A","AB"),[(1,"AB")])
        self.assertEqual(memory.route("Ab","AB"),[(-1,"Ab"),(1,"AB")])
        self.assertEqual(memory.route("AB","BA"),[(-1,"A"),(-1,"AB"),(1,"B"),(1,"BA")])
        self.assertEqual(memory.category("f f"),"equal")
        self.assertEqual(memory.category(" sf"),"mixed")
        self.assertEqual(memory.category(" o "),"single")

    def test_total_is_checked_even_if_each_contribution_is_small(self):
        left = dict(sent="a",margin=-.1)
        right = dict(sent="d",margin=.1)
        component = dict(parts={"6.fifth.up":.15,"6.within.up":.05},cuts={},rounding=0.,worst_key=0.)
        out = memory.difference(left,right,[(1,component)])
        self.assertTrue(out["fifth_dominates"])
        component["parts"]["6.within.up"] = .03
        with self.assertRaises(ValueError):
            memory.difference(left,right,[(1,component)])


if __name__=="__main__":
    unittest.main()

