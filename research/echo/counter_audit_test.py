"""E8g synthetic branch, display, action and checkpoint audit tests."""
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from . import counter
from . import counter_audit as audit
from .cursor import expected,probes
from .transfer_audit import FROZEN


def fixture(seed):
    rows = []
    meta = dict(counter=True,spacing=True,lesson=True,source="demonstration",model=None,digest=None,
                seed=seed,layout="normal" if seed==7811 else "reverse",rows=200,units=[],
                lags=dict.fromkeys(counter.ARMS,450),
                checkpoints=dict.fromkeys((*counter.ARMS,"x450-24","y450-24"),"sha"))
    for pid,(arm,stage,phase,n,parent,child) in enumerate(counter.units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,parent=parent,child=child,pid=pid)
        meta["units"].append(block)
        cues = counter.demonstrations(arm) if child else probes(seed)
        end = 3400000 if child else 4600000
        for j,cue in enumerate(cues):
            net = dict(start=end+1,end=end+50000,drive=[1.,.1],choice=0,**dict.fromkeys(FROZEN,0))
            example = expected(cue) if child else None
            answer = "a" if seed==7811 else "d"
            rows.append(dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,
                             expected=expected(cue),example=example,feedback=None,reply_to=None,
                             misleading=False,port=0,sent=answer,net=net,before="",after="",
                             stimulus=cue,demonstration=cue+(example or ""),answer=answer))
            end += 50000
    return meta,rows


class CounterAuditTests(TestCase):
    def test_padded_placement_preserves_pairings_and_probe_order(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual([s for s,k in audit.examples("y1") if k=="a"],["x "," x"]*6)
            self.assertEqual(list(audit.examples("x1"))[:4],[("x ","a"),("xx","d"),(" x","a"),("xx","d")])

    def test_disallow_swapped_padding_assistance_reuse_and_altered_clocks(self):
        meta,rows = fixture(7811)
        for i,changes in ((50,dict(cue=" x")),(52,dict(cue="x ")),(24,dict(pid=1)),
                          (25,dict(example="a")),(50,dict(feedback={})),(2,dict(noise={})),
                          (124,dict(net=rows[0]["net"])),(26,dict(net=dict(rows[26]["net"],formed=1)))):
            modified = rows.copy()
            modified[i] = dict(rows[i],**changes)
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.schedule(meta,modified)
        meta["units"][2]["parent"] = "x0"
        with self.assertRaisesRegex(ValueError,"ancestry"):
            audit.schedule(meta,rows)

    def test_matched_controls_compare_five_images_and_full_state(self):
        _,rows = fixture(7811)
        training = rows[:24]
        earlier = [dict(deepcopy(r),arm="x450-36") for r in training[:12]]
        self.assertEqual(audit.match_control("x0",training,earlier),"x450-36")
        for field in ("before","after","demonstration","answer","stimulus","net","sent"):
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,"trajectory"):
                audit.match_control("x0",training,[dict(earlier[0],**{field:None}),*earlier[1:]])

    @patch("echo.counter_audit.lesson.verify_actions",return_value={})
    def test_exact_space_count_and_delay_to_the_physical_press(self, verify):
        events = [dict(values=["spc"],origin="extern") for _ in range(84)]
        events.append(dict(t=450030,values=["a"],origin="demonstration"))
        row = dict(phase="lesson",shown=30,shown_demo=600050)
        report = audit.device(events,[row],0)
        self.assertEqual(report["host_key_delay_us"],[450000])
        self.assertEqual(report["host_display_gap_us"],[600020])
        with self.assertRaisesRegex(ValueError,"spaces"):
            audit.device(events[1:],[row],0)
        events[-1]["t"] -= 1
        with self.assertRaisesRegex(ValueError,"premature"):
            audit.device(events,[row],0)

    @patch("echo.counter_audit.cursor.cursor_grid",return_value=dict(origin=[4,8],width=5))
    @patch("echo.counter_audit.lesson.check_spikes")
    def test_preserve_exact_space_cues_and_distinguish_refractory_suppression(self, check, grid):
        _,rows = fixture(7811)
        texts = {k:k for k in ("","a","d",*probes(0))}
        images = {**texts,**{r["demonstration"]:r["demonstration"] for r in rows}}

        def change(start,end):
            if start == end:
                return dict(sensors=[])
            if end in ("a","xa","x a"," xa"):
                return dict(sensors=[1,2])
            return dict(sensors=[2,3])

        with patch.object(audit,"visual_change",change):
            visual = audit.pixels(rows,images,texts)
            self.assertEqual(visual["grid"]["cursor_x"],[4,9,14,19])
            self.assertEqual(visual["examples"]["x "]["late_spikes"],[1])
            self.assertEqual(visual["examples"][" x"]["shared"],[2])
            self.assertEqual([c.kwargs["gap"] for c in check.call_args_list],([450]*24+[300]*26)*4)
            rows[50]["stimulus"] = " x"
            with self.assertRaisesRegex(ValueError,"screen"):
                audit.pixels(rows,images,texts)

    def test_checkpoint_after_row_twelve_only(self):
        calls = []

        @contextmanager
        def fake_process(binary,source,phase,dest,lag):
            calls.append((source,dest,phase,lag))
            yield None,None,1

        args = ("binary",Path("work"),Path("source"),"x0",list(range(24)),{},{},"ad","x0-end")
        with patch.object(audit,"process",fake_process),patch.object(audit.lesson,"replay_turn") as turn, \
                patch.object(audit.journal,"fingerprint",side_effect=lambda p:p.stem):
            self.assertEqual(audit.split_replay(*args),"x0-middle")
            self.assertEqual([c.args[0] for c in turn.call_args_list],list(range(24)))
            self.assertEqual(calls,[(Path("source"),Path("work/x0-middle.nvm"),"lesson",450),
                                    (Path("work/x0-middle.nvm"),Path("work/x0-end.nvm"),"lesson",450)])
            with self.assertRaisesRegex(ValueError,"interrupted"):
                audit.split_replay(*args[:-1],"changed")
