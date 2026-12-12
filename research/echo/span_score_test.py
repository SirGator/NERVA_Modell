"""E14. Stable sources, calibration matching, paired timing and blinded evaluation."""
from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from . import span, span_score as score


def net(i):
    start = i*score.revision_score.WINDOW
    return dict.fromkeys(score.FROZEN,0) | dict(start=start+1,end=start+score.revision_score.WINDOW,
                                               choice=0,consequence=[1])


def fixture(folder,seed):
    rows,samples = [],[]
    for i,c in enumerate([None]*32+span.probes(seed)):
        r = dict(i=i,j=i if i<32 else i-32,arm="base" if i<32 else "B",
                 phase="free" if i<32 else "blind",cue=c,example=None,feedback=None,
                 net=net(i),answer="a",sent="a",before="",after="",t=0,shown=3,
                 stimulus=c or "",demonstration=c or "")
        if i<32:
            r["noise"] = dict(arrivals=[[r["net"]["start"]+10,1]])
        if c in span.FRESH:
            samples.append(dict(cue=c,samples=[[1,c],[2,c],[3,c]]))
        rows.append(r)
    for name,items in (("journal",rows),("stable",samples)):
        (folder/f"{name}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in items))
    return {s:s for s in score.DISPLAYS if s not in span.FRESH}


class SpanScoreTests(TestCase):
    def test_population_grid(self):
        self.assertEqual(len(score.PAIRS),12)
        self.assertEqual(len({score.label(*pair) for pair in score.PAIRS}),12)
        self.assertEqual(score.label(*score.GUEST),"n65536-s101")
        self.assertEqual(score.label(131072,103),"n131072-s103")
        for p in ((131072,104),(16384,101),(4096.,101)):
            with self.assertRaises(ValueError):
                score.label(*p)

    def test_only_first_112_complete_rows(self):
        for seed in (7811,7813):
            with TemporaryDirectory() as work:
                folder = Path(work)
                known = fixture(folder,seed)
                texts,info = score.prefix(folder,seed,known)
                self.assertEqual(len(texts),93)
                self.assertEqual(info["noise"],[[(10,1)]]*32)
                for key in ("journal","stable"):
                    self.assertEqual(info[key],score.journal.fingerprint(folder/f"{key}.jsonl"))
                with (folder/"journal.jsonl").open("a") as out:
                    out.write('{"i":112')
                self.assertEqual(score.prefix(folder,seed,known),(texts,info))
                with self.assertRaises(ValueError):
                    score.prefix(folder,seed,dict(known,a="different"))

    def test_missing_or_changed_exposure(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            for file in ("stable","journal"):
                known = fixture(folder,7811)
                path = folder/f"{file}.jsonl"
                lines = list(map(json.loads,path.read_text().splitlines()))
                path.write_text("".join(json.dumps(r)+"\n" for r in lines[:-1]))
                with self.assertRaises(ValueError):
                    score.prefix(folder,7811,known)
                if file=="stable":
                    lines[-1]["samples"][1][1] = "different"
                else:
                    lines[33]["net"]["increase"] = 1
                path.write_text("".join(json.dumps(r)+"\n" for r in lines))
                with self.assertRaises(ValueError):
                    score.prefix(folder,7811,known)

    def test_old_width_requires_both_exact_trace_and_state(self):
        with TemporaryDirectory() as work:
            path = Path(work)
            rows = [dict(sent=None,net=net(0))]
            file = path/"base-learn.json.gz"
            score.journal.store(file,rows)
            score.journal.store(path/"results.json",dict(checkpoints={"base":"A"},branches={
                                "base":{"trace":score.journal.fingerprint(file)}}))
            with patch.object(score.stop_birth,"verified",return_value=(path/"x0.nvm","X")) as old:
                score.verify_birth(path,"guest",(131072,102),"A",rows)
                old.assert_not_called()
                score.verify_birth(path,"guest",(4096,102),"A",rows)
                with self.assertRaises(ValueError):
                    score.verify_birth(path,"guest",(4096,102),"B",rows)
                with self.assertRaises(ValueError):
                    score.verify_birth(path,"guest",(32768,101),"A",[])

    def test_visible_history_controls_only_second_round(self):
        rec = SimpleNamespace(templates={"a":"a","d":"d",None:""},binary=None,effects={"a":[1]})
        texts = {s:s for s in score.DISPLAYS}
        history = {}
        for arm,delay in (("D",300),("L",600),("H",None),("N",None)):
            def run(binary,source,phase,target,*,lag):
                self.assertEqual((phase,lag),("lesson",delay))
                return nullcontext((None,None,0))
            with patch.object(score.Replay,"step",side_effect=[("a",net(i)) for i in range(32,56)]) as step:
                history[arm] = score.lessons(rec,texts,None,None,run,arm)
            for j,(call,r) in enumerate(zip(step.call_args_list,history[arm],strict=True)):
                cue = span.TRAIN[j%12]
                example = span.expected(cue) if arm in "DL" or (arm=="H" and j>=12 and
                                                                span.expected(cue)!="a") else None
                self.assertEqual((r["cue"],r["example"]),(cue,example))
                self.assertEqual(call.args[-1],["","",cue,cue+(example or "")])
        self.assertEqual(history["H"][:12],history["N"][:12])
        self.assertNotEqual(history["H"][12:],history["N"][12:])

    def test_blind_branches_have_no_teacher_and_score_separate_sets(self):
        texts = {s:s for s in score.DISPLAYS}
        rec = SimpleNamespace(templates={"a":"a","d":"d",None:""},seed=7813,binary=None,
                              files=texts,effects={"d":[1]},table="da")
        for offset in (32,56,116):
            def run(binary,source,phase):
                self.assertEqual(phase,"blind")
                order = iter(span.probes(rec.seed))
                clock = iter(range(offset,offset+80))
                def decide(*keys):
                    cue = next(order)
                    self.assertEqual(keys,("","",cue,cue))
                    return {"choice":0}
                def observe(effect):
                    self.assertEqual(effect,"d")
                    return net(next(clock))
                return nullcontext((decide,observe,0))
            with patch.object(span,"practice",side_effect=AssertionError):
                scores,rows = score.probe(rec,texts,None,run,offset)
            self.assertEqual(len(rows),80)
            self.assertEqual((scores["practice"],scores["fresh"],scores["new"]),(6,24,12))
            del scores["replies"][" "]
            with self.assertRaises(ValueError):
                score.scores(scores["replies"])
