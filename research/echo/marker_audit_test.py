"""E9c tests with synthetic visible responses, command timing and camera bytes."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from . import marker, marker_audit as audit
from .transfer_audit import FROZEN


def fixture(seed):
    rows = []
    table = "ad" if seed==7811 else "da"
    meta = dict(marker=True,field=True,spacing=False,lesson=True,source="environment",model=None,digest=None,
                hidden=16384,wiring=91,seed=seed,layout="normal" if seed==7811 else "reverse",
                rows=320,units=[],checkpoints=dict.fromkeys(("x0",*marker.ARMS),"hash"),
                blank="",templates={"a":"a","d":"d"})
    for pid,(arm,stage,phase,n,parent,child) in enumerate(marker.units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,parent=parent,child=child,pid=pid)
        meta["units"].append(block)
        def perform(j,cue,example=None,feedback=None):
            i = len(rows)
            sent = (None,"a","d")[j%3]
            port = table.index(sent) if sent else None
            start = (68+(0 if child else 24)+j)*50000+1
            net = dict(start=start,end=start+49999,drive=[float(port==p) for p in (0,1)],choice=port,
                       views=[[],[1],[]],**dict.fromkeys(FROZEN,0))
            rows.append(dict(i=i,j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,example=example,
                             expected=marker.mixed.expected(cue),misleading=False,feedback=feedback,
                             reply_to=i-1 if feedback else None,port=port,sent=sent,answer=sent or "",net=net))
            return sent
        if child:
            marker.practice(arm,n,perform)
        else:
            for j,cue in enumerate(marker.mixed.probes(seed)):
                perform(j,cue)
    return meta,rows


class MarkerAuditTests(TestCase):
    def test_schedule_and_sham(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual([x["count"] for x in meta["units"]],[24,56]*4)
            self.assertEqual([rows[i]["net"]["start"] for i in (0,80,160,240)],[3400001]*4)
            self.assertEqual(len([r for r in rows if r["feedback"]]),48)
            self.assertEqual("".join(rows[i]["feedback"]["text"] for i in range(241,264,3)),"ppqqqqpp")
            self.assertEqual("".join(rows[i]["feedback"]["text"] for i in range(242,264,3)),"qqppppqq")

    def test_unchanged_example_gate_for_correct_wrong_and_silent_replies(self):
        for arm in marker.ARMS:
            for g,cue in enumerate(marker.CUES):
                target = marker.mixed.expected(cue)
                for visible in ("a","d",None):
                    for step in (1,2):
                        example,feedback = marker.MarkerTutor(arm).review(g,step,visible)
                        self.assertEqual(example,target if step==1 and visible!=target else None)
                        self.assertEqual(feedback,audit.marker(arm,g,step,visible==target))

    def test_prior_visible_action_required_and_no_hidden_help(self):
        meta,rows = fixture(7811)
        for i,changes in ((0,dict(answer="d")),(1,dict(example=None)),(2,dict(example="a")),
                          (1,dict(feedback=rows[81]["feedback"])),(81,dict(reply_to=79)),
                          (81,dict(feedback=dict(rows[81]["feedback"],text="p"))),
                          (81,dict(feedback=dict(rows[81]["feedback"],score=1))),
                          (24,dict(feedback=rows[81]["feedback"])),(24,dict(example="a")),
                          (24,dict(net=dict(rows[24]["net"],views=[[2],[1],[]]))),
                          (24,dict(net=dict(rows[24]["net"],increase=1))),
                          (80,dict(net=rows[79]["net"]))):
            changed = rows.copy()
            changed[i] = dict(rows[i],**changes)
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.schedule(meta,changed)
        meta["units"][2]["parent"] = "N"
        with self.assertRaisesRegex(ValueError,"ancestry"):
            audit.schedule(meta,rows)

    def test_marker_channels_block_duplicate_spikes_during_later_volleys(self):
        views = [[82,500],[82,515],[500,515]]
        spikes = [[1,82],[1,500],[11,1156],[301,515],[721,1152]]
        net = dict(start=1,views=views,active=views[1],consequence=[],spikes=spikes)
        row = dict(net=net,arm="P",i=1,phase="lesson",port=0,example="a",cue="x ",feedback=dict(text="q"))
        projection = audit.field.projection(1,91)
        self.assertEqual(audit.check_impulses(row,views,[],projection),[(11,1156)])
        group, = audit.volleys([row,dict(row,i=3)])
        self.assertEqual(group["indices"],[1,3])
        self.assertEqual(group["waves"]["marker"]["field_spikes"],1)
        self.assertEqual(group["waves"]["cue"]["refractory"],1)
        self.assertEqual(group["waves"]["example"],dict(channels=2,refractory=2,sensory_spikes=0,field_spikes=0))
        for spike in ([301,82],[601,500],[611,1156]):
            altered = dict(row,net=dict(net,spikes=spikes+[spike]))
            with self.subTest(spike=spike),self.assertRaises(ValueError):
                audit.check_impulses(altered,views,[],projection)

    def test_confirm_actual_marker_between_capture_and_clear(self):
        windows = [dict(i=1,text="p",lo=100,hi=300)]
        visual = dict(grid=dict(origin=(0,0),width=2,height=2),displays={"":"blank","p":"p","q":"q"})
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            clock = [dict(frame=f,captured=t) for f,t in enumerate((50,200,350))]
            (folder/"clock.jsonl").write_text("\n".join(map(json.dumps,clock)))
            images = {}
            for key,level in (("blank",10),("p",100),("q",200)):
                images[key] = folder/(key+".png")
                Image.new("L",(4,2),level).save(images[key])
            video = bytes([10]*8+[101]*8+[10]*8)
            with patch.object(audit.subprocess,"check_output",return_value=video):
                seen = audit.marker_video(folder,windows,images,visual,3)
                self.assertEqual(seen,[dict(i=1,text="p",frame=1,rms=1.)])
                with self.assertRaisesRegex(ValueError,"length"):
                    audit.marker_video(folder,windows,images,visual,4)
                windows[0]["text"] = "q"
                with self.assertRaisesRegex(ValueError,"mismatch"):
                    audit.marker_video(folder,windows,images,visual,3)
                windows[0]["hi"] = 150
                with self.assertRaisesRegex(ValueError,"missed"):
                    audit.marker_video(folder,windows,images,visual,3)
