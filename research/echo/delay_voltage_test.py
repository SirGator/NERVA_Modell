"""Arithmetic checks for the delayed-feedback voltages, without a guest or simulator."""
from copy import deepcopy
import math
import unittest

from . import delay_voltage as v


def fixture(table="ad"):
    """An example reuses one marker sensor, a cue reuses one field cell."""
    origin = 50_001
    x,y = table.index("a"),table.index("d")
    a,b = v.f32(.19),v.f32(.4)
    h = v.field.EXTRA
    state = v.field.Plasticity()
    state.end = origin-1
    state.edges = {(7,x):a,(h,y):b,(h+1,y):v.f32(.05)}
    state.pending = {(7,x):(1,True),(h,y):(11,False)}
    def packet(mark):
        spikes = ([(0,7),(0,8),(10,h)] if mark else [])+[
            (1200,8),(1200,9),(1210,h),(1500,7),(1510,h+1)]
        currents = {"a":{1510:[v.update(a,True) if mark else a]},
                    "d":{1220:[v.update(b,False) if mark else b],1520:[v.f32(.05)]}}
        if mark:
            currents["a"][10] = [a]
            currents["d"][20] = [b]
        drive = [v.lesson.potential(currents[k],1520) for k in table]
        port = v.lesson.select(drive,False)
        if port is not None:
            spikes.extend([(1620,v.field.COPY+port),(8900,7),(8910,h)])
        net = dict(drive=drive,start=origin,end=origin+49_999,active=[8,9],
                   spikes=[[origin+t,s] for t,s in spikes],choice=port,
                   views=[[7,8] if mark else [],[8,9],[7]])
        return dict(net=net,sent=table[port] if port is not None else None)
    row = dict(i=81,j=1,arm="P",phase="lesson",feedback=dict(text="q"),cue="x ",
               example="a",expected="a",**packet(True))
    return row,state,packet(False)


class DelayVoltageTest(unittest.TestCase):
    def test_second_transmission_and_control(self):
        for table in ("ad","da"):
            row,state,blank = fixture(table)
            before = deepcopy((state.edges,state.pending,row,blank))
            r = v.split(row,state,table,blank)
            self.assertEqual((state.edges,state.pending,row,blank),before)
            self.assertEqual(r["sent"],dict(baseline=None,marker_only=None,update_only="a",live="a"))
            self.assertEqual(r["blank"]["drive"],r["drive"]["baseline"])
            self.assertEqual([e["at"] for e in r["events"]],[10,20,1210,1220,1510,1520])
            self.assertIsNone(r["events"][2]["live"]["a"])
            self.assertEqual(r["events"][0]["baseline"]["a"],0.)
            self.assertEqual(r["events"][-1]["live"]["d"],v.f32(.05))
            self.assertEqual((r["changed_transmissions"],r["repeated_sources"]),(2,3))
            self.assertEqual((r["strengthened"],r["weakened"]),(1,1))
            self.assertGreater(r["pending"]["a"],0.)
            self.assertLess(r["pending"]["d"],0.)
            self.assertAlmostEqual(r["ideal_terms"]["marker"]["a"],v.f32(.19)*math.exp(-1510/300))
            for key in v.KEYS:
                self.assertAlmostEqual(r["marker"][key]+r["pending"][key],r["total"][key])
                self.assertAlmostEqual(r["grouped"][key]+r["residual"][key],r["total"][key])
                self.assertLess(abs(r["rounding"]["live"][key]),1e-6)
            stats = v.summarize([r])
            self.assertEqual(stats["decisions"]["update_last"],1)
            self.assertEqual(stats["decisions"]["marker_last"],0)
            self.assertEqual(stats["blank_checks"],1)

    def test_unmarked_and_frozen_source(self):
        row,state,blank = fixture()
        row = dict(row,feedback=None,**blank)
        r = v.split(row,state,"ad",blank)
        self.assertEqual(v.magnitude(r["total"]),0.)
        self.assertEqual(r["changed_transmissions"],0)
        self.assertEqual(r["drive"]["live"],r["drive"]["update_only"])

    def test_clock_and_identity_are_checked_even_without_a_motor_connection(self):
        for case in ("source","time","order","duplicate","drive","marker"):
            row,state,blank = fixture()
            spikes = blank["net"]["spikes"]
            if case=="source":
                spikes[1][1] = 10
            if case=="time":
                spikes[1][0] += 1
            if case=="order":
                spikes[0],spikes[1] = spikes[1],spikes[0]
            if case=="duplicate":
                spikes.insert(1,spikes[0])
            if case=="drive":
                blank["net"]["drive"][0] += .01
            if case=="marker":
                blank["net"]["views"][0] = [8]
            with self.subTest(case=case),self.assertRaises(ValueError):
                v.split(row,state,"ad",blank)

    def test_wrong_entry_result_or_stale_readout_fails(self):
        row,state,blank = fixture()
        state.pending.clear()
        with self.assertRaisesRegex(ValueError,"readout"):
            v.split(row,state,"ad",blank)
        row,state,blank = fixture()
        row["net"]["drive"] = blank["net"]["drive"]
        with self.assertRaisesRegex(ValueError,"readout"):
            v.split(row,state,"ad",blank)

    def test_chronological_rounding_and_threshold(self):
        # The three coincident amplitudes sum in binary64 before casting.
        small = 2.**-24
        self.assertEqual(v.canonical([small,1.,small]),1.+2*small)
        self.assertEqual(v.canonical([1.,small,small]),1.+2*small)
        self.assertEqual(v.choice(dict(a=.25,d=0.)),None)
        self.assertEqual(v.choice(dict(a=.5,d=.5)),None)
        self.assertEqual(v.choice(dict(a=.25,d=.26)),"d")
        self.assertEqual(v.readout({1520:[1.],10:[.5]}),v.lesson.potential({10:[.5],1520:[1.]},1520))
        with self.assertRaises(ValueError):
            v.readout({1521:[1.]})

    def test_variant_must_match_position_and_live_history(self):
        row,_,blank = fixture()
        prior = dict(sent="d")
        trial = v.previous.trial_info(row,prior,"b"*64)
        trial["outcomes"] = dict(q=dict(sent=row["sent"],net=row["net"]),p=blank,blank=blank)
        self.assertIs(v.pair(trial,row,prior),blank)
        for changes in (dict(position=3),dict(i=80),dict(source="bad"),dict(shown="p")):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                v.pair(dict(trial,**changes),row,prior)
