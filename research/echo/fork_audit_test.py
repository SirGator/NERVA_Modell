"""E15. Independent policy, timing and lineage checks for every branch."""
from copy import deepcopy
import unittest

from . import fork, fork_audit as check
from .transfer_audit import WINDOW


def fixture(a,b):
    rows,units,elapsed = [],[],{"base":32*WINDOW}
    partner = fork.Partner()
    for pid,(arm,stage,phase,n,parent,child) in enumerate(fork.units(),101):
        units.append(dict(pid=pid,arm=arm,stage=stage,phase=phase,count=n,parent=parent,child=child,start=len(rows)))
        def record(j,cue=None,example=None,feedback=None):
            sent = {"a":a,"b":b}.get(arm,"a")
            port = "ad".index(sent) if sent else None
            start = elapsed[parent]+1+j*WINDOW
            drive = [float(port==i) for i in (0,1)]
            net = dict(drive=drive,start=start,end=start+WINDOW-1,choice=port,views=[[],[1] if cue else [],
                       [2] if example else []],increase=0,decrease=0,formed=0,removed=0,movement=0)
            row = dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,cue=cue,example=example,
                       sent=sent,port=port,net=net,feedback=feedback,reply_to=None,misleading=False,
                       answer=sent or "",expected=fork.expected(cue),shown=1,shown_demo=300001)
            if phase=="free":
                row["noise"] = dict(at=start+10000,drive=drive,arrivals=[],choice=port)
            rows.append(row)
            return sent
        if phase=="lesson":
            partner.practice(arm,n,record)
        elif phase=="blind":
            for j,cue in enumerate(fork.probes(7811)):
                record(j,cue)
        else:
            for j in range(n):
                record(j)
        if child:
            elapsed[child] = elapsed[parent]+n*WINDOW
    meta = dict(seed=7811,layout="normal",hidden=65536,wiring=101,lesson=True,fork=True,field=True,
                settled=True,spacing=True,source="environment",lags=dict(fork.LAGS),rows=len(rows),
                templates={"a":"a","d":"d"},blank="",checkpoints=elapsed,units=units)
    return meta,rows


class AuditTests(unittest.TestCase):
    def test_schedule(self):
        for seed in (7811,7813):
            self.assertEqual(fork.probes(seed),check.probes(seed))
        self.assertEqual(list(fork.units()),list(check.blocks()))
        for a in ("a","d",None):
            for b in ("a","d",None):
                self.assertEqual(check.schedule(*fixture(a,b)),"ad")

    def test_wrong_arms_and_test_leakage(self):
        original,rows = fixture("d","a")
        for arm,key,value in [("U","example",None),("V","example","a"),("ba","example","a"),
                              ("Z","example","d"),("A","shown_demo",150000),("AB","cue","  g"),
                              ("F","pid",1),("aa","feedback",{"text":"a"})]:
            altered = deepcopy(rows)
            next(r for r in altered if r["arm"]==arm)[key] = value
            with self.assertRaises(ValueError):
                check.schedule(original,altered)
        for key,value in [("parent","K"),("child","Z")]:
            meta = deepcopy(original)
            meta["units"][0][key] = value
            with self.assertRaises(ValueError):
                check.schedule(meta,rows)

    def test_missing_first_and_reuse(self):
        audit = check.Exposures()
        attempt = [dict(cue="  g",example=None,sent="a")]
        with self.assertRaises(ValueError):
            audit.validate("U",attempt)
        audit.validate("a",attempt)
        with self.assertRaises(ValueError):
            audit.validate("a",attempt)
