"""E9e. Exercise observation-only role recovery, timing and truncation without a guest."""
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import repeat, repeat_audit as audit


def fixture(seed):
    rows = []
    table = "ad" if seed==7811 else "da"
    meta = dict(marker=True,field=True,spacing=False,lesson=True,delay=True,lead=1200,repeat=True,
                source="environment",model=None,digest=None,hidden=16384,wiring=91,seed=seed,
                layout="normal" if seed==7811 else "reverse",rows=416,units=[],
                checkpoints=dict.fromkeys(("x0",*repeat.ARMS),"hash"),blank="",templates={"a":"a","d":"d"})
    for pid,(arm,stage,phase,n,parent,child) in enumerate(repeat.units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,parent=parent,child=child,pid=pid)
        meta["units"].append(block)
        def perform(j,cue,example=None,feedback=None):
            i = len(rows)
            sent = example or "d"
            port = table.index(sent)
            start = (68+(0 if child else 48)+j)*50000+1
            net = dict(start=start,end=start+49999,drive=[float(port==p) for p in (0,1)],choice=port,
                       views=[[],[1],[]],**dict.fromkeys(audit.FROZEN,0))
            rows.append(dict(i=i,j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,example=example,
                             expected=repeat.mixed.expected(cue),misleading=False,feedback=feedback,
                             reply_to=i-1 if feedback else None,port=port,sent=sent,answer=sent,net=net))
            return sent
        if child:
            repeat.practice(arm,n,perform)
        else:
            for j,cue in enumerate(repeat.mixed.probes(seed)):
                perform(j,cue)
    return meta,rows


def sequence(replies,arm="P"):
    return audit.roles(arm,[dict(sent=s) for s in replies])


class RepeatAuditTests(TestCase):
    @patch("echo.repeat_audit.journal.restore_frame")
    def test_intermediate_paints_are_separate_from_the_observed_frames(self,restore):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            meta = dict(settled=True,clock=1)
            rows = [dict(t=20,shown=40,sampled=60,stimulus="complete")]
            def read():
                return audit.rejected_frames(folder,folder,meta,rows,{"x":"complete"})
            self.assertEqual(read()["count"],0)
            record = dict(field="cue",t=30,frame="partial",expected="complete")
            path = folder/"incomplete.jsonl"
            path.write_text(json.dumps(record))
            self.assertEqual(read()["count"],1)
            restore.assert_called_once_with(folder,"partial",folder/"rejected.ppm")
            for change in (dict(t=41),dict(frame="complete"),dict(expected="missing")):
                path.write_text(json.dumps(dict(record,**change)))
                with self.assertRaises(ValueError):
                    read()

    def test_population_geometry_is_local_to_each_replay(self):
        sizes = [(0,0),(256,91),(256,92),(1024,93),(4096,91),(16384,91)]
        checks = [audit.Numerical("ad","echo",{}, {},n,w) for n,w in sizes]
        self.assertNotEqual(checks[1].outgoing,checks[2].outgoing)
        for check,(n,w) in zip(checks,sizes,strict=True):
            self.assertEqual((check.width,check.wiring,check.lead),(n,w,1200))
            self.assertEqual(len(check.fixed),2+3*n)
            check.changes = {("",""):[],("","x"):[82],("x","x"):[]}
            for phase,at in (("lesson",1201),("blind",301)):
                net = dict(start=1,end=50000,active=[82],views=[[],[82],[]],consequence=[],choice=None,
                           spikes=[[at,82]],drive=[0.,0.],edges=[0,0],neurons=1156+n,synapses=2+3*n,
                           **dict.fromkeys(audit.FROZEN,0))
                item = dict(net=net,sent=None)
                state = audit.field.Plasticity()
                self.assertEqual(check.packet(item,state,phase,1,[],cue="x"),[])
                self.assertEqual(state.end,50000 if phase=="lesson" else 0)
                with self.assertRaisesRegex(ValueError,"topology"):
                    check.packet(dict(item,net=dict(net,neurons=1157+n)),audit.field.Plasticity(),phase,1,[],cue="x")
        self.assertEqual((audit.field.WIDTH,audit.field.WIRING),(16384,91))
        for n,w in ((-1,91),(256,-1),(10,91),(True,0)):
            with self.assertRaisesRegex(ValueError,"population"):
                audit.Numerical("ad","echo",{}, {},n,w)

    def test_schedule_and_visibility(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual([x["count"] for x in meta["units"]],[48,56]*4)
            self.assertEqual([rows[i]["net"]["start"] for i in range(0,416,104)],[3400001]*4)
            self.assertEqual([rows[i]["net"]["start"] for i in range(48,416,104)],[5800001]*4)
            self.assertEqual(Counter(r["arm"] for r in rows if r["example"]),dict(R=12,N=25,P=25,Q=25))

    def test_recover_roles_from_replies_without_using_logged_labels(self):
        rng = random.Random(211)
        for arm in audit.ARMS:
            for _ in range(16):
                replies = rng.choices(["a","d",None],k=48)
                observed = []
                def perform(j,cue,example=None,feedback=None):
                    observed.append((j,cue,example,feedback))
                    return replies[j]
                repeat.practice(arm,48,perform)
                recovered = sequence(replies,arm)
                self.assertEqual([(r["j"],r["cue"],r["example"],r["feedback"]) for r in recovered],observed)
                self.assertEqual(recovered[0]["role"],"first")
                self.assertNotEqual(recovered[-1]["role"],"example")

    def test_fixed_control_and_marker_meanings(self):
        replies = ["d","a"]+["d"]*46
        for arm in audit.ARMS:
            plan = sequence(replies,arm)
            self.assertIsNone(plan[0]["feedback"])
            feedback = [row["feedback"] and row["feedback"]["text"] for row in plan[1:3]]
            self.assertEqual(feedback,[None,None] if arm=="N" else list("pq" if arm=="Q" else "qp"))
            for cue in ("x "," x"):
                visits = [r["stage"] for r in plan if r["role"]=="first" and r["cue"]==cue]
                self.assertEqual(visits,[1]*6 if arm=="R" else [1,2,4,8])

    def test_exact_budget_reserves_retry_and_success_resets_one_cue(self):
        correct = ["a","d"]*24
        self.assertTrue(all(r["role"]=="first" for r in sequence(correct)))
        self.assertEqual(sequence(correct[:-1]+[None])[-1]["role"],"first")
        final = sequence(correct[:-2]+[None,None])[-1]
        self.assertEqual((final["role"],final["step"],final["count"]),("retry",1,0))
        replies = ["d"]*48
        plan = sequence(replies)
        self.assertEqual((plan[-1]["stage"],plan[-1]["count"],plan[-1]["step"]),(8,3,4))
        for index in (8,11):
            changed = replies.copy()
            changed[index] = "a"
            first = [r for r in sequence(changed) if r["role"]=="first"]
            self.assertEqual([r["stage"] for r in first if r["cue"]=="x "][:3],[1,2,1])
            self.assertEqual([r["stage"] for r in first if r["cue"]==" x"][:3],[1,2,4])

    def test_no_hidden_scoring_text_or_reused_probe(self):
        meta,rows = fixture(7811)
        for i,changes in ((0,dict(answer="a")),(1,dict(misleading=True)),(2,dict(example="a")),
                          (1,dict(feedback=dict(rows[1]["feedback"],text="p"))),
                          (2,dict(reply_to=0)),(105,dict(feedback=rows[1]["feedback"])),
                          (48,dict(example="a")),(48,dict(net=dict(rows[48]["net"],formed=1))),
                          (104,dict(pid=1)),(104,dict(net=rows[48]["net"]))):
            changed = rows.copy()
            changed[i] = dict(rows[i],**changes)
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.schedule(meta,changed)
        meta["units"][2]["parent"] = "R"
        with self.assertRaisesRegex(ValueError,"ancestry"):
            audit.schedule(meta,rows)
