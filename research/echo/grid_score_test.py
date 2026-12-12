"""E13. Stable input prefix, visible feedback, unstimulated probes and response scoring."""
from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from . import grid, grid_score as score


def fixture(folder,seed,only_p=False):
    known = {s:s for s in ("",*grid.DISPLAYS[:8],*grid.NEW)}
    seen = set(known)
    rows,samples = [],[]
    for arm,phase,count in score.PREFIX:
        def perform(j,cue,example=None,feedback=None):
            tag = feedback["text"] if feedback else ""
            demo = cue+(example or "")
            sent = grid.expected(cue) if only_p else "a"
            i = len(rows)
            rows.append(dict(i=i,j=j,arm=arm,phase=phase,cue=cue,example=example,feedback=feedback,
                             reply_to=i-1 if tag else None,before="",after=tag,stimulus=cue,
                             demonstration=demo,sent=sent,answer=sent or "",t=0,input_end=3,shown=6,
                             shown_demo=9,net=dict.fromkeys(score.FROZEN,0)))
            for text,t in ((tag,3),(cue,6),(demo,9)):
                if text not in seen:
                    seen.add(text)
                    samples.append(dict(cue=text,samples=[[k,text] for k in (t-2,t-1,t)]))
            return sent
        if phase=="blind":
            for j,cue in enumerate(grid.probes(seed)):
                perform(j,cue)
        else:
            grid.practice(arm,count,perform)
    for name,items in (("journal",rows),("stable",samples)):
        (folder/f"{name}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in items))
    return known


def run(*args):
    return nullcontext((None,None,0))


class GridScoreTests(TestCase):
    def test_hash_complete_prefix_only(self):
        for seed in (7811,7813):
            with TemporaryDirectory() as work:
                folder = Path(work)
                known = fixture(folder,seed)
                result = score.prefix(folder,seed,known)
                self.assertEqual(len(result[0]),87)
                for i,key in enumerate(("journal","stable"),1):
                    path = folder/f"{key}.jsonl"
                    self.assertEqual(result[i],score.journal.fingerprint(path))
                    with path.open("a") as stream:
                        stream.write('{"i":396')
                self.assertEqual(score.prefix(folder,seed,known),result)
                with self.assertRaises(ValueError):
                    score.prefix(folder,seed,dict(known,a="different"))

    def test_prefix_does_not_invent_an_unseen_marker(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            known = fixture(folder,7811,only_p=True)
            result = score.prefix(folder,7811,known)
            self.assertEqual(len(result[0]),86)
            self.assertNotIn("q",result[0])
            with (folder/"stable.jsonl").open("a") as stream:
                stream.write('{"cue":"q"}\n')
            self.assertEqual(score.prefix(folder,7811,known),result)

    def test_reject_early_marker_missing_row_and_helped_probe(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            known = fixture(folder,7813)
            path = folder/"stable.jsonl"
            rows = list(map(json.loads,path.read_text().splitlines()))
            self.assertEqual(set(r["cue"] for r in rows[-2:]),{"p","q"})
            rows[-1]["samples"][-1][0] -= 1
            path.write_text("".join(json.dumps(r)+"\n" for r in rows))
            with self.assertRaisesRegex(ValueError,"unstable"):
                score.prefix(folder,7813,known)
            fixture(folder,7813)
            path = folder/"journal.jsonl"
            rows = list(map(json.loads,path.read_text().splitlines()))
            path.write_text("".join(json.dumps(r)+"\n" for r in rows[:-1]))
            with self.assertRaisesRegex(ValueError,"incomplete"):
                score.prefix(folder,7813,known)
            rows[133]["example"] = "a"
            path.write_text("".join(json.dumps(r)+"\n" for r in rows))
            with self.assertRaisesRegex(ValueError,"probe"):
                score.prefix(folder,7813,known)

    def test_only_screen_inputs_reach_learner(self):
        rec = SimpleNamespace(templates={"a":"a","d":"d",None:""},binary=None,effects={"a":[1]})
        texts = {s:s for s in ("","p","q",*grid.TRAIN,*(c+grid.target(c) for c in grid.TRAIN))}
        def packets():
            for j in range(60):
                t = (200+j)*score.revision_score.WINDOW
                yield "a",dict(start=t+1,end=t+score.revision_score.WINDOW,consequence=[1])
        for arm in "DCIMNQS":
            with patch.object(score.Replay,"step",side_effect=packets()) as step:
                history = score.lessons(rec,texts,None,None,run,arm)
            self.assertEqual(sum(r["example"] is not None for r in history),
                             24 if arm=="D" else 0 if arm in "IN" else 12)
            self.assertEqual(sum(r["feedback"] is not None for r in history),24 if arm in "IMQS" else 0)
            for i,(r,call) in enumerate(zip(history,step.call_args_list,strict=True)):
                cue = grid.TRAIN[i//5]
                symbol = ""
                if i%5 in (1,3) and arm in "IMQS":
                    positive = i%5==1 if arm=="S" else (grid.target(cue)=="a")!=(arm=="Q")
                    symbol = "p" if positive else "q"
                self.assertEqual(call.args[-1],["",symbol,cue,cue+(r["example"] or "")])
                self.assertEqual(score.marker(r["feedback"]),symbol)
        with self.assertRaises(ValueError):
            score.marker({"text":"p"})

    def test_scores_keep_three_groups_distinct(self):
        replies = dict.fromkeys(grid.DISPLAYS,"d")
        before = score.scores(replies)
        self.assertEqual((before["practice"],before["fresh"],before["new"]),(6,12,16))
        replies.update({s:grid.expected(s) for s in grid.FRESH})
        after = score.scores(replies)
        self.assertEqual((after["practice"],after["fresh"],after["new"]),(6,24,16))
        del replies[" "]
        with self.assertRaises(ValueError):
            score.scores(replies)

    def test_blind_branch_exposes_only_its_cue_and_the_actual_effect(self):
        labels = {s:s for s in ("",*grid.DISPLAYS)}
        rec = SimpleNamespace(templates={"a":"a","d":"d",None:""},binary=None,effects={"d":[2]},
                              files=labels,seed=7813,table="da")
        view = grid.probes(7813)
        frozen = dict.fromkeys(score.FROZEN,0)
        def branch(binary,state,phase):
            self.assertEqual(phase,"blind")
            count = 0
            def decide(*keys):
                self.assertEqual(keys,("","",view[count],view[count]))
                return {"choice":0}
            def observe(effect):
                nonlocal count
                self.assertEqual(effect,"d")
                start = (260+count)*score.revision_score.WINDOW
                count += 1
                return dict(frozen,choice=0,consequence=[2],start=start+1,end=start+score.revision_score.WINDOW)
            return nullcontext((decide,observe,0))
        with patch.object(grid,"practice",side_effect=AssertionError):
            result,records = score.probe(rec,labels,None,branch,260)
            self.assertEqual(len(records),72)
            self.assertEqual(result["replies"],dict.fromkeys(view,"d"))
            frozen["increase"] = 1
            with self.assertRaisesRegex(ValueError,"learning"):
                score.probe(rec,labels,None,branch,260)
