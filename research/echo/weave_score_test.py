"""E12. Verify presentation order, archived controls and stable three-column inputs."""
from contextlib import nullcontext
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from . import weave_score as score


def baseline(folder,seed):
    known = {s:s for s in ("",*score.contrast.DISPLAYS,
                            *(c+score.contrast.target(c) for c in score.weave.TRAIN))}
    rows,evidence = [],[]
    for i,cue in enumerate(score.weave.probes(seed)):
        rows.append(dict(i=i,j=i,arm="B",phase="blind",cue=cue,example=None,feedback=None,
                         before="",after="",stimulus=cue,demonstration=cue,sent="a",answer="a",
                         t=0,shown=3,net=dict.fromkeys(score.FROZEN,0)))
        if cue in score.weave.NEW:
            evidence.append(dict(cue=cue,samples=[[j,cue] for j in (1,2,3)]))
    for label,items in (("journal",rows),("stable",evidence)):
        (folder/f"{label}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in items))
    return known


class WeaveScoreTests(TestCase):
    def test_only_the_complete_baseline_is_consumed(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            known = baseline(path,7811)
            proof = score.prefix(path,7811,known)
            self.assertEqual(len(proof[0]),81)
            self.assertEqual(len(set(proof[0])-set(known)),28)
            self.assertEqual(proof[1],score.journal.fingerprint(path/"journal.jsonl"))
            self.assertEqual(proof[2],score.journal.fingerprint(path/"stable.jsonl"))
            with (path/"journal.jsonl").open("a") as out:
                out.write('{"i":72')
            self.assertEqual(score.prefix(path,7811,known),proof)
            with self.assertRaises(ValueError):
                score.prefix(path,7813,known)

    def test_source_disagreement_rejects_the_probe(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            known = baseline(path,7813)
            with self.assertRaisesRegex(ValueError,"shared"):
                score.prefix(path,7813,dict(known,gl="changed"))
            file = path/"stable.jsonl"
            entries = list(map(json.loads,file.read_text().splitlines()))
            entries[-1]["samples"][0][1] = "changed"
            file.write_text("".join(json.dumps(r)+"\n" for r in entries))
            with self.assertRaisesRegex(ValueError,"unstable"):
                score.prefix(path,7813,known)

    def test_shared_probes_use_image_identity_and_account_for_residual_current(self):
        def rows(cues):
            return [dict(cue=c,sent="a",net=dict(choice=0,drive=[1.,0.],views=[[],[1],[]],
                                                active=[1],consequence=[1])) for c in cues]
        old = rows(score.contrast.DISPLAYS)
        new = rows(reversed(score.weave.DISPLAYS))
        new[-1]["net"]["drive"][0] += 1e-8
        score.compare_probe(old,new)
        new[-2]["net"]["drive"][0] += 1e-8
        with self.assertRaisesRegex(ValueError,"readout"):
            score.compare_probe(old,new)
        new[-2]["net"]["drive"][0] = 1.
        new[-1]["sent"] = "d"
        with self.assertRaisesRegex(ValueError,"response"):
            score.compare_probe(old,new)

    def test_reverse_schedule_keeps_mask_in_exercise_order(self):
        rec = SimpleNamespace(templates={"a":"a","d":"d",None:""},binary=None,effects={"a":[1]})
        texts = {s:s for s in ("",*score.weave.TRAIN,
                                *(c+score.contrast.target(c) for c in score.weave.TRAIN))}
        def run(*args):
            return nullcontext((None,None,0))
        def packets():
            for j in range(56):
                t = (200+j)*score.revision_score.WINDOW
                yield "a",dict(start=t+1,end=t+score.revision_score.WINDOW,consequence=[1])
        for arm in ("I","J","H","A","N"):
            with patch.object(score.Replay,"step",side_effect=packets()):
                history,mask = score.lessons(rec,texts,None,None,run,arm)
            self.assertEqual(mask,(False,True)*4 if arm!="N" else (False,)*8)
            self.assertEqual(sum(r["example"]=="d" for r in history),5*sum(mask))

    def test_transfer_groups_are_distinct(self):
        replies = dict.fromkeys(score.weave.DISPLAYS,"d")
        before = score.scores(replies)
        self.assertEqual((before["practice"],before["fresh"],before["new"]),(4,16,16))
        replies.update({s:score.weave.expected(s) for s in score.weave.NEW})
        after = score.scores(replies)
        self.assertEqual((after["practice"],after["fresh"],after["new"]),(4,16,28))
        del replies[" "]
        with self.assertRaises(ValueError):
            score.scores(replies)
