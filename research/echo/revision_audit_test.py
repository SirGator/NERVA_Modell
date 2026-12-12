"""E10. Synthetic journals and keyboard events for both physical motor layouts."""
from collections import Counter
import unittest

from . import revision, revision_audit as audit
from .transfer_audit import FROZEN

CLOCK = 10_000_000
BLANK = "blank"
BLIND = (0,72,124,208,260,344)
VISIBLE = (108,160)
CLEARED = (244,296)


def fixture(seed=7811):
    """The fork clocks start after K. The host clock never rewinds across forks."""
    table = "ad" if seed==7811 else "da"
    meta = dict(revision=True,field=True,spacing=True,lesson=True,settled=True,lags={"wrong":600},
                hidden=32768,wiring=101,source="demonstration",model=None,digest=None,seed=seed,
                layout="normal" if seed==7811 else "reverse",blank=BLANK,templates={"a":"a","d":"d"},
                units=[],clock=CLOCK,rows=380,checkpoints={s:s for s in ("K","W","V16","V64","C16","C64")})
    ends = {"K":100*50_000}
    probes = revision.probes(seed)
    rows,events = [],[]

    def tap(t,origin,*keys):
        events.append(dict(t=t,origin=origin,type="keys",values=list(keys)))
        events.append(dict(t=t+25_000,origin=origin,type="keys",values=[]))

    for pid,(arm,stage,phase,n,parent,child) in enumerate(revision.units(),1):
        meta["units"].append(dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,
                                  pid=pid,parent=parent,child=child))
        end = ends[parent]
        for j in range(n):
            i = len(rows)
            free = phase=="free"
            cleared = free and arm in ("C16","C64")
            cue,example = None,None
            if phase=="lesson":
                cue,example = ("a","d") if (j+(seed==7813))%2==0 else ("d","a")
            elif phase=="blind":
                cue = probes[j]
            # One quiet window per practice interval, including both cleared intervals.
            sent = None if free and j==1 else "ad"[j%2]
            port = table.index(sent) if sent else None
            start = end+1
            end += 50_000
            active = [1] if cue else []
            drive = [float(p==port) for p in (0,1)]
            net = dict(start=start,end=end,choice=port,drive=drive,active=active,
                       views=[[],active,[2] if example else []],
                       consequence=[] if cleared or not sent else [3],**dict.fromkeys(FROZEN,0))
            t = CLOCK+i*4_000_000
            shown = t+300_000 if cue else t
            demo = shown+850_000 if example else shown
            decided,captured,completed = t+1_510_000,t+2_100_000,t+2_800_000
            row = dict(i=i,j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,example=example,
                       expected=revision.expected(cue),misleading=phase=="lesson",feedback=None,
                       reply_to=None,sent=sent,port=port,net=net,before=BLANK,after=BLANK,
                       stimulus=cue or BLANK,demonstration=cue+example if example else cue or BLANK,
                       answer=sent or BLANK,t=t,input_start=t,input_end=t,shown=shown,shown_demo=demo,
                       seen=t+1_500_000,decided=decided,captured=captured,completed=completed,
                       sampled=t+3_300_000)
            if free:
                row["noise"] = dict(at=start+10_000,choice=port,drive=drive,
                                    arrivals=[[start+9000,port]] if sent else [])
            if cleared:
                row.update(observed=BLANK,observed_at=captured+650_000)
            rows.append(row)
            for k,ch in enumerate(cue or ""):
                tap(t+20_000+k*60_000,"extern","spc" if ch==" " else ch)
            if example:
                tap(shown+630_000,"demonstration",example)
            if cue:
                tap(decided+20_000,"extern","ctrl","u")
            if sent:
                tap(decided+300_000,"spontaneous" if free else "neuronal",sent)
                tap((captured if cleared else completed)+250_000,"extern","ctrl","u")
        if child:
            ends[child] = end
    return meta,rows,events


def replace(items,index,**changes):
    updated = items.copy()
    updated[index] = dict(items[index],**changes)
    return updated


class RevisionScheduleTests(unittest.TestCase):
    def setUp(self):
        self.meta,self.rows,_ = fixture()

    def reject(self,i,**changes):
        with self.subTest(i=i,fields=list(changes)),self.assertRaises(ValueError):
            audit.schedule(self.meta,replace(self.rows,i,**changes))

    def test_all_380_windows_and_clocks(self):
        for seed in (7811,7813):
            meta,rows,_ = fixture(seed)
            self.assertEqual(audit.schedule(meta,rows),"ad" if seed==7811 else "da")
            self.assertEqual(len(rows),380)
            self.assertEqual(Counter(r["phase"] for r in rows),dict(blind=216,lesson=36,free=128))
            self.assertEqual([(u["arm"],u["start"],u["count"]) for u in meta["units"]],
                             [("B",0,36),("wrong",36,36),("W",72,36),("V16",108,16),
                              ("V16",124,36),("V64",160,48),("V64",208,36),("C16",244,16),
                              ("C16",260,36),("C64",296,48),("C64",344,36)])
            self.assertEqual([rows[u["start"]]["net"]["start"] for u in meta["units"]],
                             [1+50_000*n for n in (100,100,136,136,152,152,200,136,152,152,200)])
            first = "ad" if seed==7811 else "da"
            self.assertEqual([r["cue"]+r["example"] for r in rows[36:72]],[first,first[::-1]]*18)
            for i in BLIND:
                self.assertEqual([r["cue"] for r in rows[i:i+36]],revision.probes(seed))

    def test_settings_and_fork_ancestry(self):
        for changes in (dict(revision=False),dict(settled=False),dict(spacing=False),
                        dict(lags={"wrong":450}),dict(hidden=16384),dict(wiring=91),
                        dict(model="tutor"),dict(digest="unregistered"),dict(source="environment"),
                        dict(layout="reverse"),dict(rows=379),dict(checkpoints={"K":"K"})):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                audit.schedule(dict(self.meta,**changes),self.rows)
        for i,changes in ((0,dict(parent="W")),(1,dict(count=35)),(3,dict(parent="K")),
                          (5,dict(parent="W")),(7,dict(parent="V16")),(9,dict(parent="W")),
                          (10,dict(pid=1))):
            units = replace(self.meta["units"],i,**changes)
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.schedule(dict(self.meta,units=units),self.rows)

    def test_reordered_or_missing_record_and_forged_choice(self):
        for i in (0,35,71,107,123,159,207,243,259,295,343,378):
            changed = self.rows.copy()
            changed[i],changed[i+1] = changed[i+1],changed[i]
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.schedule(self.meta,changed)
        for changed in (self.rows[:-1],self.rows+[self.rows[-1]]):
            with self.assertRaises(ValueError):
                audit.schedule(dict(self.meta,rows=len(changed)),changed)
        self.reject(36,cue="d",example="a",expected="d")
        self.reject(36,example="a")
        self.reject(36,misleading=False)
        self.reject(36,expected="d")
        self.reject(37,port=0)
        self.reject(72,net=dict(self.rows[72]["net"],drive=[0.,1.]))
        self.reject(108,noise=dict(self.rows[108]["noise"],at=1))
        self.reject(244,noise=dict(self.rows[244]["noise"],choice=1))
        self.reject(296,net=dict(self.rows[296]["net"],start=1,end=50_000))

    def test_all_six_probes_are_unaided_and_frozen(self):
        for i in BLIND:
            row = self.rows[i]
            for changes in (dict(cue=self.rows[i+1]["cue"]),dict(example="a"),dict(reply_to=i-1),
                            dict(feedback={"text":"p"}),dict(misleading=True),dict(noise={})):
                self.reject(i,**changes)
            for views in ([[4],[1],[]],[[],[1],[5]]):
                self.reject(i,net=dict(row["net"],views=views))
            for k in FROZEN:
                self.reject(i,net=dict(row["net"],**{k:1}))
        d = next(r["i"] for r in self.rows[:36] if r["cue"]=="d")
        self.reject(d,expected="a")

    def test_capture_is_not_the_control_observation(self):
        for i in CLEARED:
            row = self.rows[i]
            self.assertEqual((row["answer"],row["observed"],row["net"]["consequence"]),("a",BLANK,[]))
            self.reject(i,answer=BLANK)
            self.reject(i,answer="d")
            self.reject(i,observed="a")
            self.reject(i,net=dict(row["net"],consequence=[3]))
            self.reject(i+1,answer="unknown")
            for j in (i,i+1):
                r = self.rows[j]
                self.reject(j,observed_at=r["captured"])
                self.reject(j,observed_at=r["completed"]+1)
                for key in ("observed","observed_at"):
                    altered = self.rows.copy()
                    altered[j] = {k:v for k,v in r.items() if k!=key}
                    with self.subTest(i=j,key=key),self.assertRaises(ValueError):
                        audit.schedule(self.meta,altered)
                # The last allowed timestamp is inclusive.
                audit.schedule(self.meta,replace(self.rows,j,observed_at=r["completed"]))

    def test_only_c_free_windows_can_claim_a_second_capture(self):
        for i in (*BLIND,36,*VISIBLE):
            self.reject(i,observed=BLANK)
            self.reject(i,observed_at=self.rows[i]["completed"])
            self.reject(i,observed=BLANK,observed_at=self.rows[i]["completed"])
        for i in VISIBLE:
            self.reject(i,answer=BLANK)
            self.reject(i,example="d")
            self.reject(i,feedback={"text":"q"})
        for i in VISIBLE+CLEARED:
            self.reject(i,net=dict(self.rows[i]["net"],views=[[],[1],[]]))


class RevisionDeviceTests(unittest.TestCase):
    def setUp(self):
        _,self.rows,self.events = fixture()

    def event(self,i,origin):
        row = self.rows[i]
        return next(j for j,e in enumerate(self.events) if row["t"]<=e["t"]<row["sampled"]
                    and e["origin"]==origin and e["values"])

    def test_every_physical_press_and_release(self):
        for seed in (7811,7813):
            _,rows,events = fixture(seed)
            result = audit.device(events,rows,CLOCK)
            self.assertEqual(result["events"],2920)
            self.assertEqual(result["taps"],dict(extern=1048,neuronal=252,demonstration=36,spontaneous=124))
        for events in (self.events[:-1],self.events[1:],self.events+self.events[-2:]):
            with self.assertRaises(ValueError):
                audit.device(events,self.rows,CLOCK)

    def test_attribution_and_order(self):
        for i,origin in ((0,"extern"),(36,"demonstration"),(72,"neuronal"),
                         (108,"spontaneous"),(244,"spontaneous"),(296,"extern")):
            j = self.event(i,origin)
            for index,changes in ((j,dict(origin="teacher")),(j,dict(values=["ret"])),
                                  (j+1,dict(values=["a"])),(j+1,dict(t=self.events[j]["t"]))):
                with self.subTest(i=i,index=index,changes=changes),self.assertRaises(ValueError):
                    audit.device(replace(self.events,index,**changes),self.rows,CLOCK)
        for i in (108,244,296):
            j = self.event(i,"spontaneous")
            reordered = self.events.copy()
            reordered[j:j+4] = reordered[j+2:j+4]+reordered[j:j+2]
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.device(reordered,self.rows,CLOCK)

    def test_unreported_demonstration_before_a_blind_decision(self):
        for i in BLIND:
            row = self.rows[i]
            t = row["shown"]+100_000
            j = next(j for j,e in enumerate(self.events) if e["t"]>t)
            self.assertLess(t+25_000,row["seen"])
            self.assertLess(t+25_000,self.events[j]["t"])
            extra = [dict(t=t,origin="demonstration",type="keys",values=["d"]),
                     dict(t=t+25_000,origin="demonstration",type="keys",values=[])]
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.device(self.events[:j]+extra+self.events[j:],self.rows,CLOCK)

    def test_clear_must_be_on_the_correct_side_of_observation(self):
        for i in VISIBLE+CLEARED:
            j = self.event(i,"extern")
            row = self.rows[i]
            t = (row["completed"] if i in CLEARED else row["captured"])+250_000
            changes = replace(self.events,j,t=t)
            changes = replace(changes,j+1,t=t+25_000)
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.device(changes,self.rows,CLOCK)
        for i in CLEARED:
            j = self.event(i,"extern")
            at = self.events[j+1]["t"]
            with self.subTest(i=i),self.assertRaises(ValueError):
                audit.device(self.events,replace(self.rows,i,observed_at=at-1),CLOCK)
            self.assertFalse(any(self.rows[i+1]["t"]<=e["t"]<self.rows[i+1]["sampled"]
                                 for e in self.events))
