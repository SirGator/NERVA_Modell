"""E8e synthetic schedule, device and restart checks without a guest or model."""
from copy import deepcopy
from contextlib import contextmanager
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from . import dose, dose_audit as audit
from .lesson import TARGET, blind


def fixture(seed=7811):
    common = dict(seed=seed,layout="normal" if seed==7811 else "reverse",spacing=True,
                  lesson=True,iso="debian",binary="echo-space",blank="b",templates={},mislead=12)
    parent = dict(**common,checkpoints={s:s+"-12" for s in dose.BASES},hashes={"journal.jsonl":"old"})
    meta = dict(**common,dose=True,source="demonstration",model=None,digest=None,
                parent_journal="old",rows=192,units=[],checkpoints={},
                lags={a:int(a[1:4]) for a in dose.ARMS})
    for base in dose.BASES:
        meta["checkpoints"][base+"-12"] = base+"-12"
    rows = []
    for pid,(arm,stage,phase,n,source,dest) in enumerate(dose.units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,count=n,parent=source,child=dest,pid=pid,start=len(rows))
        meta["units"].append(block)
        if dest:
            meta["checkpoints"][dest] = dest
        end = (44+int(source.split("-")[1]))*50000
        cues = dose.demonstrations(arm) if dest else blind(seed)
        for j,cue in enumerate(cues):
            net = dict(start=end+1,end=end+50000,drive=[.5,.1],choice=0)
            rows.append(dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,net=net,
                             cue=cue,expected=TARGET[cue],example=TARGET[cue] if dest else None,
                             port=0,sent="a" if seed==7811 else "d",feedback=None,reply_to=None,
                             misleading=False,shown=1,shown_demo=1+1000*meta["lags"][arm] if dest else 1))
            end += 50000
    return meta,parent,rows


def histories():
    old,previous = [],[]
    for i in range(56):
        packet = dict(start=i*50000+1,end=(i+1)*50000)
        if i < 44:
            old.append(dict(net=packet,stage="calibration" if i<32 else "mislead"))
        else:
            for arm in dose.BASES:
                previous.append(dict(net=packet,arm=arm,phase="lesson"))
    old.insert(32,dict(net=None,stage="before"))
    previous.insert(12,dict(net=None,arm="x300",phase="blind"))
    return old,previous


class DoseAuditTests(TestCase):
    def test_correct_dose_and_frozen_clock_overlaps(self):
        for seed in (7811,7813):
            meta,parent,rows = fixture(seed)
            self.assertEqual(audit.schedule(meta,parent,rows),meta["units"])
            self.assertEqual([rows[i]["net"]["start"] for i in (0,12,24,36,48)],
                             [2800001,3400001,3400001,4000001,2800001])
            # Both processes start at the same model time, but neither can
            # inherit its counterpart's post-probe history or process ID.
            self.assertNotEqual(rows[12]["pid"],rows[24]["pid"])

    def test_incomplete_or_wrong_parent_or_crossed_branch(self):
        meta,parent,rows = fixture()
        for change in (dict(parent_journal="other"),dict(binary="rebuild"),dict(dose=False),
                       dict(layout="reverse"),dict(mislead=4),dict(lags={**meta["lags"],"x450-24":300})):
            with self.subTest(change=change),self.assertRaises(ValueError):
                audit.schedule(dict(meta,**change),parent,rows)
        swapped = deepcopy(meta)
        swapped["checkpoints"]["x300-12"] = "y300-12"
        with self.assertRaisesRegex(ValueError,"checkpoint"):
            audit.schedule(swapped,parent,rows)
        swapped = deepcopy(meta)
        swapped["units"][2]["parent"] = "x300-12"
        with self.assertRaisesRegex(ValueError,"ancestry"):
            audit.schedule(swapped,parent,rows)
        with self.assertRaisesRegex(ValueError,"incomplete"):
            audit.schedule(meta,parent,rows[:-1])

    def test_unannounced_hint_gap_reuse_and_wrong_time(self):
        meta,parent,rows = fixture()
        for i,change in ((0,dict(cue="xx",expected="d",example="d")),(24,dict(pid=rows[12]["pid"])),
                         (0,dict(shown_demo=300000)),(12,dict(example="a")),(36,dict(feedback={})),
                         (1,dict(noise={})),(24,dict(net=rows[36]["net"])),(95,dict(sent="d"))):
            with self.subTest(i=i),self.assertRaises(ValueError):
                altered = rows.copy()
                altered[i] = dict(rows[i],**change)
                audit.schedule(meta,parent,altered)

    def test_delay_applies_to_the_press_as_well_as_the_image(self):
        r = dict(i=0,phase="lesson",arm="x300-24",cue="x",example="a",sent="d",feedback=None,
                 t=10,input_start=10,input_end=10,shown=20,shown_demo=300040,seen=300050,
                 decided=300060,captured=300090,completed=300100,sampled=300120)
        events = []
        for t,origin,keys in ((11,"extern",["x"]),(300020,"demonstration",["a"]),
                              (300063,"extern",["ctrl","u"]),(300072,"neuronal",["d"]),
                              (300110,"extern",["ctrl","u"])):
            events.extend(dict(origin=origin,type="keys",t=t+j,values=v) for j,v in enumerate((keys,[])))
        self.assertEqual(audit.device(events,[r],0)["host_key_delay_us"]["x300-24"],[300000])
        events[2]["t"] -= 1
        with self.assertRaisesRegex(ValueError,"early demonstration"):
            audit.device(events,[r],0)

    @patch("echo.dose_audit.journal.fingerprint",side_effect=lambda path:path.stem)
    def test_replay_never_carries_over_probe_or_unrelated_branch(self, fingerprint):
        meta,parent,rows = fixture()
        old,earlier = histories()
        verified = {b:dict(sha256=b+"-12",next=2800001) for b in dose.BASES}
        calls = []

        def observe(binary,source,dest,training,probe,chain,images,displays,table,*,lag):
            self.assertEqual(len(training),len(probe))
            self.assertTrue(all(r["phase"]=="blind" for r in probe))
            self.assertEqual(chain[-1]["end"]+1,training[0]["net"]["start"])
            calls.append((source,dest,len(chain),lag))
            return dict(sha256=dest.stem,next=training[-1]["net"]["end"]+1)

        args = (Path("run"),Path("temporary"),"binary",meta,rows,old,earlier,verified,{}, {})
        with patch.object(audit.order,"replay_arm",observe):
            states = audit.replay(*args)
            self.assertEqual(len(states),12)
            self.assertEqual(len(calls),8)
            self.assertEqual(calls[:2],[
                (Path("run/x300-12.nvm"),Path("temporary/x300-24.nvm"),56,300),
                (Path("temporary/x300-24.nvm"),Path("temporary/x300-36.nvm"),68,300)])
            self.assertEqual([n for _,_,n,_ in calls],[56,68]*4)
            self.assertEqual([lag for *_,lag in calls],[300]*4+[450]*4)
            verified["x300"]["sha256"] = "incorrect"
            with self.assertRaisesRegex(ValueError,"changed E8d state"):
                audit.replay(*args)

    def test_uninterrupted_controls_use_all_three_training_blocks(self):
        _,_,rows = fixture()
        _,prior = histories()
        states = {b+"-36":dict(sha256=b) for b in dose.BASES}
        sessions = []

        @contextmanager
        def capture(binary,source,phase,dest,lag):
            sessions.append((source,phase,lag))
            yield None,None,1

        args = ("binary","wrong",Path("work"),prior,rows,{},{},"ad",states)
        with patch.object(audit,"process",capture), patch.object(audit.lesson,"replay_turn") as turn, \
                patch.object(audit.journal,"fingerprint",side_effect=lambda p:p.stem.split("-")[1]):
            outputs = audit.uninterrupted(*args)
            self.assertEqual(len(outputs),4)
            self.assertEqual(sessions,[("wrong","lesson",lag) for lag in (300,300,450,450)])
            self.assertEqual([call.args[0]["phase"] for call in turn.call_args_list],["lesson"]*144)
            self.assertEqual([call.args[0]["net"]["start"] for call in turn.call_args_list],
                             [i*50000+1 for i in range(44,80)]*4)
            states["x300-36"]["sha256"] = "different"
            with self.assertRaisesRegex(ValueError,"trajectory differs"):
                audit.uninterrupted(*args)
