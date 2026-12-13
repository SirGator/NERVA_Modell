"""H176. Synthetic schedules, input traces and raster checks. No recordings or guest."""
from collections import Counter
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from observatory import instruction, rig
from . import panel_desk as desk, panel_study as lab


class PanelPlan(unittest.TestCase):
    def test_equal_lessons_and_held_out_panel(self):
        self.assertEqual(lab.TRAIN, ("A","B","AA","AB","BB","BA"))
        self.assertEqual(desk.INDICES, (*range(38,42), *range(46,62)))
        for arm, part, seq in lab.runs("train"):
            base = 38 if arm[-1] == "A" else 46
            self.assertEqual(part, 0)
            self.assertEqual([t-base for t,_,_ in seq], [0,1,3,2,2,3,1,0])
            self.assertEqual([c for _,c,_ in seq], [["b"]]*4+[["n"]]*4)
            for t, cue, again in seq:
                self.assertEqual(desk.layout(t), arm[-1])
                self.assertEqual(desk.TASKS[t], desk.TASKS[38+t-base])
                self.assertIn("Kindly", desk.TASKS[t])
                self.assertEqual(again, t%2 == 0)
                shown = [lab.lab.teacher(cue, again, s) for s in range(6)]
                self.assertEqual(shown, [cue,["backspace"]]+([cue,["backspace"]] if again else [[],[]])+[[],[]])
        self.assertEqual([j for j in range(48) if lab.new_scene("train", j)], list(range(0,48,4)))

    def test_balanced_pairs_and_scenes(self):
        cases = list(lab.schedule())
        self.assertEqual(Counter((c.arm,c.task,c.cue) for c in cases),
                         Counter((a,t,h) for a in ("AA","AB","BB","BA") for t in range(50,62) for h in "pz"))
        for j,c in enumerate(cases):
            self.assertEqual((c.part,c.gate,c.count), (j%24,2,6))
            self.assertEqual(desk.layout(c.task), "ABC"[j//8%3])
            self.assertEqual(desk.TASKS[c.task], desk.TASKS[34+(c.task-50)%4].replace("Please","Now"))
            self.assertEqual(lab.new_scene("tests",j), j%4 == 0)
            self.assertEqual([c.external(s) for s in range(6)], [[c.cue],["backspace"],[],[],[],[]])
        for a,b in zip(cases[::2], cases[1::2], strict=True):
            self.assertEqual((a.arm,a.cue,a.task), (b.arm,b.cue,b.task^1))
        self.assertEqual(Counter((c.task,c.cue) for c in cases[::2]),
                         {(t,h):2 for t in range(50,62) for h in "pz"})
        for phase,n in (("train",48),("tests",96)):
            for j in (-1,n):
                with self.assertRaisesRegex(ValueError,"sequence bound"):
                    lab.new_scene(phase,j)

    def test_shared_checkpoint_then_distinct_endpoints(self):
        runs = [dict(arm=a,count=48,pending=[],tick=lab.START+1536*(len(a)-1),
                     save=f"train/states/{a}-0.nvm",after=a) for a in lab.TRAIN]
        meta = dict(completed=True,study="same",runs=runs)
        with patch.object(lab.k,"read",return_value=meta), patch.object(lab.journal,"fingerprint",return_value="same"):
            for arm in lab.ARMS:
                self.assertEqual(lab.origin(Path(),{},"train",arm)[1:], (arm[0],lab.START+1536,"balanced"))
                self.assertEqual(lab.origin(Path(),{},"tests",arm)[1:], (arm,lab.START+3072,"signed"))
            runs[0]["pending"] = ["b"]
            with self.assertRaisesRegex(ValueError,"course origin"):
                lab.origin(Path(),{},"train","AB")
            meta["completed"] = False
            with self.assertRaisesRegex(ValueError,"course origin"):
                lab.origin(Path(),{},"tests","AB")


class PanelPreparation(unittest.TestCase):
    def test_exact_keyboard_and_mouse_sequence(self):
        for task,label in ((50,None),(54,"Apps"),(58,"Programs")):
            new = list(desk.plan(task,True))
            existing = list(desk.plan(task,False))
            self.assertEqual([(k,v) for k,v,_ in existing],
                             [("keys",v) for v in (["ctrl","u"],["alt","tab"],["ctrl","a"],
                              *instruction.keypresses(desk.TASKS[task]),["ctrl","s"],["alt","tab"])])
            self.assertEqual(new[-(len(existing)-1):],existing[1:])
            prefix = new[:len(new)-len(existing)+1]
            if label is None:
                self.assertFalse(prefix)
            else:
                self.assertEqual([v for k,v,_ in prefix if k=="click"], [["right"],["left"]])
                keys = [v for k,v,_ in prefix if k=="keys"]
                typed = [v for code in instruction.keypresses(label) for v in (["end"],code)]
                self.assertEqual(keys,[["down"],["ret"],["ctrl","a"],["backspace"],*typed,["alt","f4"]])

    def test_physical_log_and_settling_delay(self):
        # Exercise the actual key/button logger and auditor against a synthetic clock.
        rows = []
        device = rig.Device(None,rows.append)
        device.send = Mock()
        clock = 0
        def sleep(seconds):
            nonlocal clock
            clock += round(seconds*1_000_000)
        with patch.object(desk,"snapshot") as restore, patch.object(desk.time,"sleep",sleep), \
             patch.object(rig,"now",lambda:clock), patch.object(desk,"now",lambda:clock):
            desk.arrange(device,58,16,True)
            restore.assert_called_once_with(None,name=desk.BLANK)
        def replay(end):
            with patch.object(lab.k.h,"lines",return_value=rows):
                events = lab.k.Events(Path(),0)
                lab.actions(events,16,58,True,0,end)
                events.finish()
        replay(clock)
        with self.assertRaisesRegex(ValueError,"preparation delay"):
            replay(clock-1)
        next(e for e in rows if e["type"]=="button")["origin"] = "neuronal"
        with self.assertRaisesRegex(ValueError,"expected extern button"):
            replay(clock)


class PanelDisplay(unittest.TestCase):
    def calibration(self, change=None):
        # Last row of the Xfce strip (26) and first background row (27) are distinct.
        pitch = 1280*3
        tops = {s:bytes(26*pitch)+bytes([ord(s)])*pitch for s in "ABC"}
        bands = [bytes([j+1])*(55*pitch) for j in range(8)]
        entries = [dict(index=t,task=desk.TASKS[t],scene=desk.layout(t),image=t,
                        fresh=j%4==0,end=j+1) for j,t in enumerate(desk.INDICES)]
        meta = dict(protocol="H176",role="setup",devices=lab.k.DEVICES,clock=0,source="ok",completed=1,
                    entries=entries,hashes={p:"ok" for p in ("actions.jsonl","clock.jsonl","guest.mp4")})
        def pixels(folder,t):
            idx = (t-38)%4 if t<50 else 4+(t-50)%4
            top, band = tops[desk.layout(t)], bands[idx]
            if t==61 and change=="panel":
                top = tops["A"]
            if t==61 and change=="task":
                band = bands[6]
            raw = top+bytes(53*pitch)+band+bytes((800-135)*pitch)
            if t==61 and isinstance(change,int):
                i = change*pitch
                raw = raw[:i]+bytes([raw[i]^1])+raw[i+1:]
            return raw
        with patch.multiple(lab.k,read=Mock(return_value=meta),pixels=pixels,Events=Mock()), \
             patch.object(lab.journal,"fingerprint",return_value="ok"), \
             patch.multiple(lab,actions=Mock(),PANELS={s:sha256(v).hexdigest() for s,v in tops.items()},
                            TEXTS=tuple(sha256(b).hexdigest() for b in bands)):
            return lab.setup(Path())[1]

    def test_repeated_text_under_different_panels(self):
        bands = self.calibration()
        self.assertEqual(bands[38:42],bands[46:50])
        self.assertEqual(bands[50:54],bands[54:58])
        self.assertEqual(bands[50:54],bands[58:62])
        self.assertEqual(len(set(filter(None,bands))),8)

    def test_wrong_panel_text_or_single_changed_pixel(self):
        for fault in ("panel","task",26,27,79,80,134,135,799):
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError,"display"):
                self.calibration(fault)

    def test_handover_only_after_exact_match(self):
        # The final RGB byte differs until the last permitted snapshot.
        rgb = bytes(1280*800*3)
        ppm = b"P6\n1280 800\n255\n"+rgb
        bad = ppm[:-1]+b"\x01"
        study = dict(images={"50":sha256(b"1280,800:"+rgb).hexdigest()},artifacts={"signed":"id"})
        device, take, query = Mock(), Mock(), Mock()
        with patch.object(desk,"arrange"), patch.object(lab.time,"sleep"), patch.object(lab.shutil,"copy2") as save, \
             patch.object(Path,"read_bytes",side_effect=[bad]*11+[ppm]+[bad]*12):
            lab.ready(device,take,Path(),study,Path("tests"),50,0)
            self.assertEqual(take.call_count,12)
            save.assert_not_called()
            take.reset_mock()
            with patch.object(lab.journal,"fingerprint",return_value="id"), \
                 patch.multiple(lab,origin=Mock(return_value=("start","id",0,"signed")),budget=Mock(),
                                sizes=Mock(),Resources=Mock(),process=Mock(return_value=nullcontext(({"pid":1},query)))), \
                 patch.object(lab.lab,"turn") as turn, self.assertRaisesRegex(ValueError,"unmatched desktop"):
                lab.case((device,None,take,Path()),Path("tests"),study,next(lab.runs("tests")),0,0,Mock())
            save.assert_called_once_with(Path("ready.ppm"),Path("tests/failed-tests-0.ppm"))
            self.assertEqual(take.call_count,12)
            device.log.assert_not_called()
            turn.assert_not_called()
            query.assert_not_called()
