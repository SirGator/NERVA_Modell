"""E8f probe audit tests. All displays, clocks and checkpoints are synthetic."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from . import cursor, cursor_audit as audit
from .transfer_audit import FROZEN


def fixture(seed):
    meta = dict(cursor=True,lesson=True,source=None,layout="normal" if seed==7811 else "reverse",
                seed=seed,units=[],checkpoints=dict.fromkeys(cursor.ARMS,"sha"),rows=156)
    rows = []
    for pid,(arm,stage,phase,count,parent,child) in enumerate(cursor.units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,count=count,parent=parent,child=child,
                     start=len(rows),pid=pid)
        meta["units"].append(block)
        end = {"base":1600000,"wrong":2200000}.get(arm,3400000)
        for j,cue in enumerate(cursor.probes(seed)):
            net = dict(start=end+1,end=end+50000,drive=[.1,.2],choice=None,**dict.fromkeys(FROZEN,0))
            rows.append(dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,
                             expected=cursor.expected(cue),example=None,feedback=None,reply_to=None,
                             misleading=False,port=None,sent=None,net=net))
            end += 50000
    return meta,rows


def pictures(temp,space=0):
    images = {}
    for i,text in enumerate(("","a","x","x "," x","xx"," ","  ")):
        pic = Image.new("RGB",(12,4))
        for j,ch in enumerate((*text,None)):
            v = {"a":128,"x":64," ":space,None:255}[ch]
            pic.paste((v,v,v),(4*j,0,4*j+4,4))
        path = Path(temp)/f"{i}.ppm"
        pic.save(path)
        images[text] = path
    return images


class CursorAuditTests(TestCase):
    def test_schedule_and_unscored_spaces(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual({r["cue"] for r in rows if r["expected"] is None},{" ","  "})
            index = next(i for i,r in enumerate(rows) if r["cue"]==" ")
            rows[index]["expected"] = "a"
            with self.assertRaisesRegex(ValueError,"cue"):
                audit.schedule(meta,rows)

    def test_refuse_hidden_assistance_lag_or_plasticity(self):
        meta,rows = fixture(7811)
        for index,changes in ((1,dict(example="d")),(0,dict(feedback={})),(11,dict(noise={})),
                              (26,dict(pid=1)),(2,dict(net=dict(rows[2]["net"],formed=1))),
                              (52,dict(net=rows[26]["net"]))):
            altered = rows.copy()
            altered[index] = dict(rows[index],**changes)
            with self.subTest(index=index),self.assertRaises(ValueError):
                audit.schedule(meta,altered)
        with self.assertRaisesRegex(ValueError,"settings"):
            audit.schedule(dict(meta,source="ai"),rows)

    def test_uniform_fake_spaces_and_moved_cursor(self):
        with TemporaryDirectory() as temp:
            images = pictures(temp)
            texts = {k:k for k in images}
            self.assertEqual(audit.cursor_grid(texts,images)["cursor_x"],[0,4,8])
            with self.assertRaisesRegex(ValueError,"RGB|cursor"):
                audit.cursor_grid(texts,{**images,"x ":images["x"]})
            # A consistently encoded marker is still not an empty terminal cell.
            with self.assertRaisesRegex(ValueError,"blank"):
                audit.cursor_grid(texts,pictures(temp,space=1))

    def test_parent_history_excludes_interleaved_probes_and_other_doses(self):
        packets = [dict(start=50000*i+1,end=50000*(i+1)) for i in range(68)]
        older = [dict(stage="calibration" if i<32 else "mislead",net=n) for i,n in enumerate(packets[:44])]
        spaced = [dict(arm="x450",phase="lesson",net=n) for n in packets[44:56]]
        trained = [dict(arm="x450-24",phase="lesson",net=n) for n in packets[56:]]
        older.insert(32,dict(stage="before",net=None))
        spaced.append(dict(arm="x450",phase="blind",net=None))
        trained.extend([dict(arm="x450-36",phase="lesson",net=None),dict(arm="x450-24",phase="blind",net=None)])
        for k,n in (("base",32),("wrong",44),("x450-24",68)):
            self.assertEqual(audit.history(k,older,spaced,trained),packets[:n])
        with self.assertRaisesRegex(ValueError,"history"):
            audit.history("x300-24",older,spaced,trained)

    def test_action_in_unchanged_control_is_rejected(self):
        @contextmanager
        def fake_process(*args):
            yield lambda *_:dict(choice=0,noise=None),None,1

        chain = [dict(edges=[2,2],neurons=1156,synapses=6,**dict.fromkeys(FROZEN,0))]
        with patch.object(audit.journal,"fingerprint",return_value="hash"), \
                patch.object(audit.lesson,"graph",return_value={}),patch.object(audit,"reconstruct"), \
                patch.object(audit,"process",fake_process), \
                patch.object(audit.lesson,"independent_drive",return_value=[1.,0.]), \
                patch.object(audit.lesson,"replay_turn",return_value=dict(chain[0],drive=[1.,0.])):
            with self.assertRaisesRegex(ValueError,"action without"):
                audit.replay_arm("echo","checkpoint","hash",chain,[dict(i=0)],"ad",{"b":"blank"},{"":"b"})
