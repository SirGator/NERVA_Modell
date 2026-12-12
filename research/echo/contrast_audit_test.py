"""E11. Negative controls for archived instruction, independent probes and exact exposure times."""
from copy import deepcopy
import unittest

from . import contrast as live, contrast_audit as audit
from .transfer_audit import FROZEN, WINDOW


def fixture(seed):
    table = "ad" if seed==7811 else "da"
    meta = dict(contrast=True,field=True,lesson=True,settled=True,source="environment",
                seed=seed,layout="normal" if seed==7811 else "reverse",rows=584,
                hidden=32768,wiring=101,blank="",templates={"a":"a","d":"d"},
                units=[],checkpoints=dict.fromkeys(("V64",*live.ARMS)))
    rows = []
    end = {"V64":200*WINDOW}
    for pid,(arm,stage,phase,n,parent,child) in enumerate(live.units(),1):
        block = []
        if phase=="lesson":
            def perform(j,cue,example=None):
                block.append((cue,example))
                return "a"
            live.live(arm,n,perform)
        elif phase=="blind":
            block = [(c,None) for c in live.probes(seed)]
        else:
            block = [(None,None)]*56
        meta["units"].append(dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,
                                  pid=pid,parent=parent,child=child))
        now = end[parent]
        for j,(cue,example) in enumerate(block):
            port = table.index("a")
            motor = [float(p==port) for p in (0,1)]
            net = dict(start=now+1,end=now+WINDOW,drive=motor,choice=port,**dict.fromkeys(FROZEN,0),
                       views=[[],[1] if cue else [],[2] if example else []])
            r = dict(arm=arm,stage=stage,phase=phase,cue=cue,example=example,i=len(rows),j=j,
                     expected=live.expected(cue),sent="a",answer="a",net=net,pid=pid,port=port,
                     misleading=False,feedback=None,reply_to=None)
            if phase=="free":
                r["noise"] = dict(at=now+10001,drive=motor,choice=port,arrivals=[])
            rows.append(r)
            now += WINDOW
        if child:
            end[child] = now
    return meta,rows


class ContrastAudit(unittest.TestCase):
    def test_schedule(self):
        for seed,table in ((7811,"ad"),(7813,"da")):
            self.assertEqual(audit.schedule(*fixture(seed)),table)

    def test_nonobservational_or_assisted_probe(self):
        meta,rows = fixture(7811)
        for i,k,v in ((0,"cue","g "),(0,"example","a"),(72,"example","a"),(73,"example","a"),
                      (80,"example",None),(85,"example","d"),(100,"answer","d"),(135,"feedback","a"),
                      (201,"example",None),(329,"example","a"),(456,"cue","a"),(583,"observed","a")):
            bad = [*rows]
            bad[i] = dict(rows[i],**{k:v})
            with self.subTest(i=i,k=k), self.assertRaises(ValueError):
                audit.schedule(meta,bad)
        for i,k,v in ((0,"formed",1),(0,"views",[[2],[1],[]]),(200,"start",42)):
            bad = [*rows]
            bad[i] = dict(rows[i],net=dict(rows[i]["net"],**{k:v}))
            with self.assertRaises(ValueError):
                audit.schedule(meta,bad)
        meta["units"][3]["parent"] = "A"
        with self.assertRaises(ValueError):
            audit.schedule(meta,rows)

    def test_rotation_and_silence(self):
        adaptive = (True,False,False,True,True,False,False,False)
        def block(mask):
            return [dict(cue=cue,example="ad"[i%2] if mask[i] and 1<=j<=5 else None,
                         sent=None if mask[i] else "ad"[i%2])
                    for i,cue in enumerate(audit.TRAIN) for j in range(7)]
        self.assertEqual(audit.examples("A",block(adaptive)),list(adaptive))
        for t,arm in enumerate("RP",1):
            shifted = adaptive[-t:]+adaptive[:-t]
            self.assertEqual(audit.examples(arm,block(shifted),adaptive),list(shifted))
            with self.assertRaises(ValueError):
                audit.examples(arm,block(adaptive),adaptive)

    def test_last_of_three_identical_samples(self):
        rows = [dict(t=1,shown=4,shown_demo=7,cue="lg",example="d",before="",after="",sent="a",
                     answer="a",stimulus="C",demonstration="D")]
        samples = [dict(cue="lg",samples=[[n,"C"] for n in (2,3,4)]),
                   dict(cue="lgd",samples=[[n,"D"] for n in (5,6,7)])]
        known = {"":"","a":"a"}
        self.assertEqual(audit.confirm(samples,rows,known)["lgd"],"D")
        for i,j,key,v in ((0,1,1,"D"),(1,0,0,4),(1,2,0,8),(0,0,0,3)):
            other = deepcopy(samples)
            other[i]["samples"][j][key] = v
            with self.assertRaises(ValueError):
                audit.confirm(other,rows,known)
        for other in (samples[:1],samples+samples):
            with self.assertRaises(ValueError):
                audit.confirm(other,rows,known)
