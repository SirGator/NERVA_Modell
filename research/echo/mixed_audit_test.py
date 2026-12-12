"""E9a audit tests with synthetic arms, images and probe clocks."""
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from . import cursor, mixed, mixed_audit as audit
from .transfer_audit import FROZEN


def fixture(seed):
    rows = []
    meta = dict(mixed=True,spacing=True,lesson=True,source="demonstration",model=None,digest=None,
                seed=seed,layout="normal" if seed==7811 else "reverse",rows=272,units=[],
                lags=dict.fromkeys(mixed.ARMS,450),
                checkpoints={arm:arm for arm in (*mixed.ARMS,"x450-24","y450-24")})
    ends = {"x450-24":3400000,"y450-24":3400000}
    for pid,(arm,stage,phase,n,parent,child) in enumerate(mixed.units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,parent=parent,child=child,pid=pid)
        meta["units"].append(block)
        cues = mixed.demonstrations(arm) if child else mixed.probes(seed)
        end = ends[parent]
        for j,cue in enumerate(cues):
            net = dict(start=end+1,end=end+50000,drive=[1.,.1],choice=0,
                       spikes=[[end+301,ord(cue[0])]],**dict.fromkeys(FROZEN,0))
            example = mixed.expected(cue) if child else None
            answer = "a" if seed==7811 else "d"
            rows.append(dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,
                             expected=mixed.expected(cue),example=example,feedback=None,reply_to=None,
                             misleading=False,port=0,sent=answer,net=net,before="",after="",
                             stimulus=cue,demonstration=cue+(example or ""),answer=answer))
            end += 50000
        if child:
            ends[child] = end
    return meta,rows


def original(rows,first,seed):
    training = [r for r in rows if r["arm"][0]==first and r["phase"]=="lesson"]
    keyed = {r["cue"]:r for r in rows if r["arm"]==first+"12" and r["phase"]=="blind"}
    result = [dict(deepcopy(r),arm=first+"1") for r in training]
    for j,cue in enumerate(cursor.probes(seed)):
        net = deepcopy(keyed[cue]["net"])
        start = 4600001+j*50000
        net.update(start=start,end=start+49999,spikes=[[start+300,ord(cue[0])]])
        result.append(dict(keyed[cue],j=j,arm=first+"1",net=net))
    return result


class MixedAuditTests(TestCase):
    def test_schedule_and_own_effects(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual([x["count"] for x in meta["units"]],[9,56,15,56,10,56,14,56])
            self.assertEqual(audit.expected("d"),"d")
            self.assertIsNone(audit.expected("  "))
            self.assertEqual({s for s in audit.MIXED if audit.expected(s)=="d"},set(mixed.MIXED))

    def test_no_hidden_example_label_or_intermediate_plasticity(self):
        meta,rows = fixture(7811)
        idx = next(i for i,r in enumerate(rows) if r["cue"]=="d")
        for i,changes in ((0,dict(cue=" x")),(9,dict(pid=1)),(9,dict(example="a")),
                          (idx,dict(expected="a")),(2,dict(noise={})),(66,dict(net=rows[0]["net"])),
                          (11,dict(net=dict(rows[11]["net"],formed=1)))):
            modified = rows.copy()
            modified[i] = dict(rows[i],**changes)
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.schedule(meta,modified)
        meta["units"][2]["parent"] = "x450-24"
        with self.assertRaisesRegex(ValueError,"ancestry"):
            audit.schedule(meta,rows)

    def test_match_by_cue_permits_only_a_shift_of_the_model_clock(self):
        for seed in (7811,7813):
            _,rows = fixture(seed)
            for first in "xy":
                old = original(rows,first,seed)
                self.assertEqual(audit.compare(first,rows,old),dict(arm=first+"1",training=24,blind=26))
                altered = deepcopy(old)
                altered[13]["net"]["drive"][0] += .1
                with self.assertRaisesRegex(ValueError,"training trajectory"):
                    audit.compare(first,rows,altered)
                old[-1]["net"]["spikes"][0][0] -= 1
                with self.assertRaisesRegex(ValueError,"final probe"):
                    audit.compare(first,rows,old)

    @patch("echo.mixed_audit.cursor.cursor_grid",return_value=dict(origin=[4,8],width=5))
    @patch("echo.mixed_audit.lesson.check_spikes")
    def test_ordered_pairs_require_distinct_images_even_when_sensor_sets_overlap(self,check,grid):
        _,rows = fixture(7811)
        texts = {k:k for k in ("","a","d","x a"," xa","xxd",*cursor.DISPLAYS)}
        images = {**texts,**{r["cue"]:r["cue"] for r in rows}}
        def response(a,b):
            return dict(sensors=[] if a==b else [1,2])
        with patch.object(audit,"visual_change",response):
            result = audit.pixels(rows,images,texts)
            self.assertEqual(len(result["cue_channels"]),56)
            self.assertEqual(result["distinct_maps"],1)
            self.assertEqual(result["reversed_pairs"]["be"],2)
            self.assertEqual(check.call_count,272)
            next(r for r in rows if r["cue"]=="be")["stimulus"] = "eb"
            with self.assertRaisesRegex(ValueError,"screen"):
                audit.pixels(rows,images,texts)

    def test_resume_from_fifth_singleton_preserves_the_training_history(self):
        meta,rows = fixture(7811)
        states = {b:dict(sha256=b,next=3400001) for b in audit.counter.BASES}
        states.update({c+"1":dict(sha256=c+"12",next=4600001) for c in "xy"})
        histories = {b:[dict(end=3400000)]*68 for b in audit.counter.BASES}
        calls = []
        def replay(binary,source,dest,learn,blind,chain,images,displays,table,lag):
            calls.append((source,len(chain),len(learn)))
            self.assertEqual(len(blind),56)
            self.assertEqual(lag,450)
            return dict(sha256=dest.stem,next=blind[0]["net"]["start"])
        with patch.object(audit.order,"replay_arm",replay),patch.object(audit,"original_order",return_value=26), \
                patch.object(audit.journal,"fingerprint",side_effect=lambda p:p.stem):
            checked,_ = audit.replay(Path("run"),Path("tmp"),"echo",meta,rows,"ad",{},{},histories,
                                     dict(checkpoints=states))
            self.assertEqual(len(checked),6)
            self.assertEqual(calls,[(Path("run/x450-24.nvm"),68,9),(Path("tmp/x5.nvm"),77,15),
                                    (Path("run/y450-24.nvm"),68,10),(Path("tmp/y5.nvm"),78,14)])
            self.assertEqual(len(histories["x12"]),92)
            self.assertEqual(len(histories["y12"]),92)
