"""Small synthetic E7 cases. No guest, shell commands or archived measurement files."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import Image

from .command_audit import (CALIBRATION, COPY, EXTRA, FIXED, FROZEN, PORTS,
                            PRACTICE, WIDTH, WINDOW, check_rows, detectors, f32, fixed_inputs,
                            keyboard, probe, reconstruct, schedule, score, select, update,
                            verify_actions, visual_change)


def device_trial():
    """One external pair and one shortened terminal test with silent decisions."""
    rows, events = [], []
    plan = [("practice",0,i,k,0) for i,k in enumerate(("s","ret"))]
    plan += [("home",0,i,k,0) for i,k in enumerate(("l","s","ret",None,None,None))]

    def tap(t, origin, *keys):
        for delta, values in enumerate((list(keys),[])):
            events.append(dict(t=t+delta, origin=origin, type="keys", values=values))

    for i, keys in enumerate((("alt","f2"),("ctrl","a"), *((k,) for k in "mousepad"), ("ret",))):
        tap(10+2*i, "extern", *keys)
    for i, (_,trial,slot,key,span) in enumerate(plan):
        t = 100+i*100
        rows.append(dict(t=t, seen=t+10, decided=t+20, ready=t if i<2 else t+30,
                         captured=t+40, sampled=t+50, sent=key))
        if i<2:
            tap(t+1, "demonstration", key)
            if slot:
                tap(t+41, "extern", "ctrl","a")
                tap(t+43, "extern", "backspace")
        else:
            if slot==0:
                events.append(dict(t=t-1, origin="extern", type="snapshot", values=["large"]))
                tap(t+1, "extern", key)
                tap(t+21, "extern", "backspace")
            if key:
                tap(t+31, "neuronal", key)
            if slot==5:
                tap(t+41, "extern", "ctrl","u")
                tap(t+43, "extern", "ctrl","l")
    return events, rows, plan


def row_fixture():
    plan, rows = list(schedule(7711)), []
    table, start = keyboard("normal"), CALIBRATION*WINDOW+1
    cells = detectors()
    for i,(phase,trial,slot,key,span) in enumerate(plan):
        practice = i < PRACTICE
        port = table.index(key) if key else None
        copy = port if practice else rows[-1]["port"] if slot else None
        drive = [1. if n == port else 0. for n in range(PORTS)]
        net = dict(start=start, end=start+span-1, choice=port, drive=drive, hidden=WIDTH, neurons=EXTRA+WIDTH,
                   edges=[0]*PORTS, synapses=FIXED, context_edges=0, routes=0, active=[],
                   spikes=[] if copy is None else [[start,COPY+copy]], **dict.fromkeys(FROZEN,0))
        if practice and slot:
            net["spikes"].extend([start+10,c] for c in cells[rows[-1]["copy"],copy])
        pair = (0,1,"a","b") if practice or not slot else (2,3,"a","c")
        rows.append(dict(net=net, i=i, pid=int(practice), phase=phase, trial=trial, slot=slot,
                         expected=None if practice else key, port=port, copy=copy, sent=key,
                         t=0, seen=1, ready=2, captured=3, input_start=pair[0], input_end=pair[1],
                         before=pair[2], after=pair[3], base="a", answer="c"))
        start += span
    return rows, plan, table


class CommandAuditTests(TestCase):
    def test_schedule_and_full_six_decisions(self):
        plan = list(schedule(7713))
        self.assertEqual(len(plan), 304)
        self.assertEqual([x[3] for x in plan[:2]], ["d","ret"])
        pairs = Counter((a[3],b[3]) for a,b in zip(plan[:PRACTICE:2],plan[1:PRACTICE:2],strict=True))
        self.assertEqual((len(pairs),pairs["s","ret"],sum(pairs.values())),(10,8,80))
        tests = plan[PRACTICE:]
        actions = [step[3] for step in tests]
        self.assertTrue(all(result["passed"] for result in score(tests,actions).values()))
        actions[5] = "ret"
        home = score(tests,actions)["home"]
        self.assertEqual((home["exact"],home["single_enter"],home["submissions"]), (7,7,9))
        self.assertFalse(home["passed"])
        with self.assertRaisesRegex(ValueError, "incomplete probes"):
            score(tests,actions[:-1])

    def test_layout_and_readout(self):
        self.assertEqual(keyboard("normal")[-1], keyboard("reverse")[-1])
        self.assertEqual(keyboard("reverse")[0], "z")
        self.assertEqual(select([0.]*26+[.25001]),26)
        self.assertIsNone(select([0.]*26+[.25]))
        self.assertIsNone(select([0.]*25+[1.,1.]))
        with self.assertRaisesRegex(ValueError, "potentials"):
            select([0.]*26)

    def test_external_enter_cannot_impersonate_neuronal_enter(self):
        events,rows,plan = device_trial()
        result = verify_actions(events,rows,0,plan)
        self.assertEqual(result["enter"], {"demonstration":1, "neuronal":1, "extern":1})
        index = next(i for i,e in enumerate(events) if e["origin"]=="neuronal" and e["values"]==["ret"])
        for event in events[index:index+2]:
            event["origin"] = "extern"
        with self.assertRaisesRegex(ValueError, "device event"):
            verify_actions(events,rows,0,plan)

    def test_snapshot_identity_release_timing_and_unaccounted_key(self):
        events,rows,plan = device_trial()
        for case in ("snapshot","release","extra"):
            modified = deepcopy(events)
            if case == "snapshot":
                next(e for e in modified if e["type"]=="snapshot")["values"] = ["eSevenVar"]
            elif case == "release":
                modified[1]["t"] = modified[0]["t"]
            else:
                modified.extend(events[-2:])
            with self.subTest(case=case), self.assertRaises(ValueError):
                verify_actions(modified,rows,0,plan)

    def test_actual_feedback_and_restart(self):
        rows,plan,table = row_fixture()
        meta = dict(restart_at=PRACTICE)
        check_rows(rows,meta,table,plan)
        for key,value in (("after","wrong"),("copy",None),("input_end",4),("pid",1)):
            modified = deepcopy(rows)
            modified[PRACTICE+1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_rows(modified,meta,table,plan)

    def test_visual_change_must_arrive_after_readout(self):
        rows,plan,table = row_fixture()
        net = rows[PRACTICE+1]["net"]
        net["active"] = [5]
        net["spikes"].append([net["start"]+8000,5])
        check_rows(rows,dict(restart_at=PRACTICE),table,plan)
        net["spikes"][-1][0] -= 1
        with self.assertRaisesRegex(ValueError, "visual spike timing"):
            check_rows(rows,dict(restart_at=PRACTICE),table,plan)

    def test_spurious_extra_cell_during_practice(self):
        rows,plan,table = row_fixture()
        rows[0]["net"]["spikes"].append([rows[0]["net"]["start"]+10, EXTRA])
        with self.assertRaisesRegex(ValueError, "practice spikes"):
            check_rows(rows,dict(restart_at=PRACTICE),table,plan)

    def test_projection_and_local_weight_rules(self):
        self.assertEqual(list(fixed_inputs(width=1)), [(1162,27,f32(.92)),(1157,27,f32(.84)),(1154,27,f32(.84))])
        at = update(0., True)
        self.assertAlmostEqual(at, .1478562)
        self.assertLess(update(at,False),at)
        nets = [dict(spikes=[[t,COPY],[t+600,COPY+26]], formed=int(i==0),
                     increase=int(i==2), decrease=0, removed=0, movement=at if i==2 else 0.)
                for i,t in enumerate((1,50001,100001))]
        self.assertEqual(reconstruct(nets), {(COPY,26):at})
        nets[2]["movement"] = 0.
        with self.assertRaisesRegex(ValueError, "weight update"):
            reconstruct(nets)
        self.assertEqual(reconstruct([dict(nets[0], spikes=[[1,COPY],[801,COPY+26]], formed=0)]), {})

    def test_replay_feeds_back_its_own_choice(self):
        calls = []

        def query(before, after, copy, span):
            calls.append((before,after,copy,span))
            action = 26 if len(calls)==1 else None
            return dict(choice=action, drive=[0.]*26+[int(action is not None)], **dict.fromkeys(FROZEN,0))

        rows = [dict(before="a",after="b",slot=i,copy=5) for i in (0,1,2,0)]
        result = probe(query,rows,{"a":"X","b":"Y"},keyboard("normal"),False)
        self.assertEqual(result,["ret",None,None,None])
        self.assertEqual(calls, [("X",img,p,WINDOW) for img,p in zip("YYXY",(None,26,None,None),strict=True)])

    def test_retinal_change_uses_signed_full_image(self):
        with TemporaryDirectory() as work:
            a,b = (Path(work)/name for name in ("before.ppm","after.ppm"))
            frame = Image.new("RGB",(32,32))
            frame.save(a)
            frame.putpixel((22,20),(255,255,255))
            frame.save(b)
            self.assertEqual(visual_change(a,a)["sensors"],[])
            result = visual_change(a,b)
            self.assertEqual((result["changed"],result["box"]), (1,(22,20,23,21)))
            self.assertEqual(sorted((v+576)%1152 for v in result["sensors"]), visual_change(b,a)["sensors"])
