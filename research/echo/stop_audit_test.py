"""E9f. Test the independent reconstruction on synthetic observations only."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
import random
from unittest import TestCase
from unittest.mock import MagicMock

from . import mixed, stop, stop_audit as audit
from .transfer_audit import FROZEN

BUDGET = {"S":48,"K":32,"L":48}
CYCLE = ("x ","xx"," x","xx")


def observed(replies):
    return [dict(sent=key) for key in replies]


def boundary(last):
    """CheckEchoStop.lean, boundary. Three failed retries lengthen groups 3, 4 and 6."""
    rows = []
    for group in range(14):
        cue = CYCLE[group%4]
        key = "d" if cue=="xx" else "a"
        rows.append((cue,"first",None))
        rows.extend([(cue,"example",key)]*(2 if group in (3,4,6) else 1))
        rows.append((cue,"retry",None if group<3 else key))
    return rows+[(" x","first","a"),("xx","first","d"),("x ","first",last)]


def fixture(seed=7811,short=None):
    """An error in the third first attempt makes the first possible stop window nine.

    A forced S length also adjusts every block offset, test clock and total, so a
    validator cannot catch a false stop simply by comparing the recorded counts.
    """
    table = "ad" if seed==7811 else "da"
    meta = dict(stop=True,settled=True,repeat=True,marker=True,field=True,spacing=False,
                lesson=True,delay=True,lead=1200,source="environment",model=None,digest=None,
                hidden=32768,wiring=101,seed=seed,layout="normal" if seed==7811 else "reverse",
                units=[],checkpoints=dict.fromkeys(("x0","S","K","L"),"hash"),blank="",
                templates={"a":"a","d":"d"})
    rows = []
    for arm in BUDGET:
        exposures = []
        def perform(j,cue,example=None,feedback=None):
            sent = None if j==2 else ("d" if cue=="xx" else "a")
            exposures.append((cue,example,feedback,sent))
            return sent
        stop.practice("L" if arm=="S" and short is not None else arm,BUDGET[arm],perform)
        if arm=="S" and short is not None:
            exposures = exposures[:short]
        start = 68*50_000+1
        for phase in ("lesson","blind"):
            learn = phase=="lesson"
            stage = "training" if learn else "immediate"
            pid = len(meta["units"])+1
            packet = exposures if learn else [(c,None,None,"d") for c in stop.probes(seed)]
            meta["units"].append(dict(arm=arm,stage=stage,phase=phase,start=len(rows),
                                      count=len(packet),parent="x0" if learn else arm,
                                      child=arm if learn else None,pid=pid))
            for j,(cue,example,feedback,sent) in enumerate(packet):
                i = len(rows)
                port = table.index(sent) if sent is not None else None
                net = dict(start=start,end=start+49_999,choice=port,drive=[float(port==p) for p in (0,1)],
                           views=[[2] if feedback else [],[1],[3] if example else []],
                           **dict.fromkeys(FROZEN,0))
                rows.append(dict(i=i,j=j,arm=arm,pid=pid,stage=stage,phase=phase,cue=cue,
                                 example=example,feedback=feedback,reply_to=i-1 if feedback else None,
                                 expected=stop.expected(cue),misleading=False,port=port,sent=sent,
                                 answer=sent or "",net=net))
                start += 50_000
    return dict(meta,rows=len(rows)),rows


class StopRoleTests(TestCase):
    def test_lean_boundary_same_length_opposite_outcomes(self):
        for last in ("a",None,"d"):
            trace = boundary(last)
            rows = observed(key for cue,role,key in trace)
            plan = audit.roles("S",rows)
            self.assertEqual(len(plan),48)
            self.assertEqual([(r["cue"],r["role"]) for r in plan],[(c,k) for c,k,_ in trace])
            self.assertEqual(Counter(r["role"] for r in plan),dict(first=17,example=17,retry=14))
            self.assertEqual([r["group"] for r in plan if r["role"]=="first" and r["stage"]==2],
                             [3,4,6])
            self.assertIs(audit.mastered(plan,rows),last=="a")
            self.assertIs(audit.mastered(plan[:-1],rows[:-1]),False)
            for forged in (rows[:-1],rows+[dict(sent="a")]):
                with self.assertRaises(ValueError):
                    audit.roles("S",forged)

    def test_earliest_stop_and_reset_on_silence_or_wrong_first(self):
        for bad in (None,"d"):
            # The aided attempt and the successful retry do not restore the lost evidence.
            # The next three independent responses include xx twice.
            rows = observed(["a","d",bad,"a","a","d","a","d","a"])
            plan = audit.roles("S",rows)
            self.assertEqual([r["role"] for r in plan[2:5]],["first","example","retry"])
            self.assertEqual([r["feedback"]["text"] for r in plan[3:5]],["q","p"])
            self.assertEqual([r["cue"] for r in plan[5:]],["xx","x ","xx"," x"])
            for i in range(1,len(plan)+1):
                self.assertIs(audit.mastered(plan[:i],rows[:i]),i==9)
            # Even a failed retry cannot erase a subsequent run of independent successes.
            rows[4]["sent"] = None
            self.assertIs(audit.mastered(audit.roles("S",rows),rows),True)
            for forged in (rows[:3],rows[:4],rows[:5],rows[:8],rows+[dict(sent=None)]):
                with self.assertRaises(ValueError):
                    audit.roles("S",forged)

    def test_limits_and_last_available_retry(self):
        self.assertEqual(len(audit.roles("S",observed("ada"))),3)
        for arm,n in BUDGET.items():
            for length in (0,n-1,n+1):
                with self.subTest(arm=arm,length=length),self.assertRaises(ValueError):
                    audit.roles(arm,observed([None]*length))
        for arm,keys in (("P","ada"),("S","adaa"),("S","adz"),("S","ad"),("K","ada"),("L","ada")):
            with self.subTest(arm=arm,keys=keys),self.assertRaises(ValueError):
                audit.roles(arm,observed(keys))
        # Same first 31 decisions, different remaining budgets.
        rows = observed(list("ad"*15)+[None]*18)
        short = audit.roles("K",rows[:32])
        long = audit.roles("L",rows)
        self.assertEqual(short[:31],long[:31])
        self.assertEqual((short[-1]["role"],short[-1]["count"],short[-1]["step"]),("retry",0,1))
        self.assertEqual((long[31]["role"],long[32]["role"]),("example","retry"))
        self.assertIs(audit.mastered(short,rows[:32]),False)

    def test_reconstruct_from_actions_and_ignore_extra_annotations(self):
        rng = random.Random(4903)
        for _ in range(16):
            replies = rng.choices(["a","d",None],k=48)
            plans = {}
            for arm,limit in BUDGET.items():
                reference = []
                def perform(j,cue,example=None,feedback=None):
                    reference.append((j,cue,example,feedback))
                    return replies[j]
                n = stop.practice(arm,limit,perform)
                rows = observed(replies[:n])
                plan = audit.roles(arm,rows)
                plans[arm] = plan
                self.assertEqual([(r["j"],r["cue"],r["example"],r["feedback"]) for r in plan],reference)
                fake = [dict(r,role="retry",expected="h",example="a",cue="hj",feedback=None)
                        for r in rows]
                self.assertEqual(audit.roles(arm,fake),plan)
                self.assertIs(audit.mastered(plan,fake),audit.mastered(plan,rows))
            self.assertEqual(plans["S"],plans["L"][:len(plans["S"])])


class StopScheduleTests(TestCase):
    def test_dynamic_boundaries_and_motor_layouts(self):
        for seed in (7811,7813):
            meta,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual([u["count"] for u in meta["units"]],[9,84,32,84,48,84])
            self.assertEqual([rows[u["start"]]["net"]["start"] for u in meta["units"]],
                             [3400001,3850001,3400001,5000001,3400001,5800001])
            for n in (3,8,10,48):
                with self.subTest(seed=seed,n=n),self.assertRaises(ValueError):
                    audit.schedule(*fixture(seed,n))

    def test_wrong_ancestry_or_recording_settings(self):
        meta,rows = fixture()
        for change in (dict(stop=False),dict(repeat=False),dict(lead=300),dict(hidden=16384),
                       dict(wiring=91),dict(model="tutor"),dict(layout="reverse"),
                       dict(rows=len(rows)+1),dict(checkpoints={"x0":"hash"})):
            with self.subTest(change=change),self.assertRaises(ValueError):
                audit.schedule(dict(meta,**change),rows)
        for index,change in ((0,dict(count=48)),(1,dict(parent="L")),(2,dict(parent="S")),
                             (3,dict(start=0)),(4,dict(pid=1))):
            units = meta["units"].copy()
            units[index] = dict(units[index],**change)
            with self.subTest(index=index),self.assertRaises(ValueError):
                audit.schedule(dict(meta,units=units),rows)

    def test_visible_action_motor_clock_and_feedback(self):
        meta,rows = fixture()
        for i,changes in ((0,dict(answer="d")),(2,dict(answer="other")),(2,dict(port=1)),
                          (0,dict(net=dict(rows[0]["net"],drive=[0.,1.]))),
                          (3,dict(feedback=dict(rows[3]["feedback"],text="p"))),
                          (4,dict(example="a")),(4,dict(reply_to=0)),(5,dict(misleading=True)),
                          (9,dict(net=dict(rows[9]["net"],start=5800001,end=5850000))),
                          (9,dict(pid=rows[0]["pid"])),(93,dict(j=1))):
            altered = rows.copy()
            altered[i] = dict(rows[i],**changes)
            with self.subTest(i=i,changes=changes),self.assertRaises(ValueError):
                audit.schedule(meta,altered)

    def test_unseen_tasks_cannot_replace_training_or_earlier_probes(self):
        singles = {s for c in "hjrt" for s in (c,c+" "," "+c)}
        pairs = {a+b for a in "hjrt" for b in "hjrt"}
        meta,rows = fixture(7813)
        for arm in BUDGET:
            probe = [r for r in rows if r["arm"]==arm and r["phase"]=="blind"]
            self.assertEqual(len(probe),84)
            self.assertEqual({r["cue"] for r in probe if r["cue"] not in mixed.DISPLAYS},singles|pairs)
            self.assertTrue(all(r["expected"]==("a" if r["cue"] in singles else "d")
                                for r in probe if r["cue"] in singles|pairs))
        for i,cue in ((0,"h "),(3," h"),(9,"hj"),(9,"jh")):
            if rows[i]["cue"]==cue:
                continue
            altered = rows.copy()
            altered[i] = dict(rows[i],cue=cue,expected=stop.expected(cue))
            with self.subTest(i=i,cue=cue),self.assertRaises(ValueError):
                audit.schedule(meta,altered)
        for original,replacement in (("hj","jh"),("bb","hh"),("t "," t"),("h","b")):
            i = next(r["i"] for r in rows if r["cue"]==original)
            altered = rows.copy()
            altered[i] = dict(rows[i],cue=replacement)
            with self.subTest(cue=original),self.assertRaises(ValueError):
                audit.schedule(meta,altered)

    def test_no_blind_help_or_plasticity_in_any_arm(self):
        meta,rows = fixture()
        for arm in BUDGET:
            row = next(r for r in rows if r["arm"]==arm and r["cue"]=="hj")
            assist = [dict(example="d"),dict(feedback=rows[3]["feedback"],reply_to=row["i"]-1),
                      dict(reply_to=row["i"]-1),dict(expected="a"),dict(misleading=True)]
            nets = [dict(row["net"],views=v) for v in ([[2],[1],[]],[[],[1],[3]])]
            nets.extend(dict(row["net"],**{k:1}) for k in FROZEN)
            for changes in assist+[dict(net=n) for n in nets]:
                altered = rows.copy()
                altered[row["i"]] = dict(row,**changes)
                with self.subTest(arm=arm,changes=changes),self.assertRaises(ValueError):
                    audit.schedule(meta,altered)


class StableDisplayTests(TestCase):
    def setUp(self):
        _,rows = fixture()
        self.novel = []
        self.records = []
        for r in rows:
            if r["arm"]!="S" or r["phase"]!="blind" or r["cue"] in mixed.DISPLAYS:
                continue
            t = r["i"]*100
            image = sha256(r["cue"].encode()).hexdigest()
            self.novel.append(dict(r,t=t,shown=t+30,stimulus=image))
            self.records.append(dict(cue=r["cue"],samples=[[t+i,image] for i in (10,20,30)]))
        self.assertEqual(len(self.novel),28)

    def verify(self,records,*,digest=None,known=None):
        # Exercise the real checksum calculation while keeping the log in memory.
        raw = "".join(json.dumps(item)+"\n" for item in records)
        folder = MagicMock()
        log = folder.__truediv__.return_value
        log.read_text.return_value = raw
        log.open.return_value = BytesIO(raw.encode())
        meta = dict(hashes={"stable.jsonl":digest or sha256(raw.encode()).hexdigest()})
        texts = dict(known or {})
        audit.stable(folder,meta,self.novel,texts)
        return texts

    def test_new_views_need_three_identical_ordered_captures(self):
        self.assertEqual(self.verify(self.records),{r["cue"]:r["stimulus"] for r in self.novel})
        first = self.records[0]
        a,b,c = first["samples"]
        for samples in ([a,b],[a,b,c,c],[a,[b[0],"partial"],c],[b,a,c],[a,a,c],
                        [[a[0]-10,a[1]],b,c],[a,b,[c[0]-1,c[1]]],[a,b,[c[0]+1,c[1]]]):
            with self.subTest(samples=samples),self.assertRaises(ValueError):
                self.verify([dict(first,samples=samples),*self.records[1:]])

    def test_no_reused_images_renamed_or_missing_samples(self):
        for records in (self.records[:-1],self.records[::-1],[self.records[1],*self.records[1:]]):
            with self.assertRaises(ValueError):
                self.verify(records)
        with self.assertRaises(ValueError):
            self.verify(self.records,digest="0"*64)
        with self.assertRaises(ValueError):
            self.verify(self.records,known={"b":self.novel[0]["stimulus"]})
        duplicate = self.novel[0]["stimulus"]
        self.novel[1]["stimulus"] = duplicate
        self.records[1]["samples"] = [[t,duplicate] for t,_ in self.records[1]["samples"]]
        with self.assertRaises(ValueError):
            self.verify(self.records)
