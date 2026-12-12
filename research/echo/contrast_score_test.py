"""E11. Frozen input prefix, balanced dose controls and separate test families."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from . import contrast_score as score


def prefix_fixture(folder,seed):
    known = {s:s for s in ("",*score.revision.DISPLAYS)}
    seen = set(known)
    samples,rows = [],[]
    for arm,phase,n in score.PREFIX:
        for j in range(n):
            if phase=="blind":
                cue,example = score.contrast.probes(seed)[j],None
            else:
                cue = score.contrast.TRAIN[j//7]
                key = score.contrast.target(cue)
                show = arm=="D" or key!="a"
                example = key if show and 0<j%7<6 else None
            appended = cue+(example or "")
            rows.append(dict(i=len(rows),j=j,arm=arm,phase=phase,cue=cue,example=example,
                             feedback=None,before="",after="",stimulus=cue,demonstration=appended,
                             sent="a",answer="a",net=dict.fromkeys(score.FROZEN,0),
                             t=0,shown=3,shown_demo=6 if example else 3))
            for token,end in ((cue,3),(appended,6)):
                if token not in seen:
                    seen.add(token)
                    samples.append(dict(cue=token,samples=[[end-i,token] for i in (2,1,0)]))
    for file,items in (("journal",rows),("stable",samples)):
        (folder/f"{file}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in items))
    return known


class ContrastTests(TestCase):
    def test_prefix_is_independent_of_further_appends(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            known = prefix_fixture(path,7811)
            texts,digest,stable = score.prefix(path,7811,known)
            self.assertEqual(len(texts),81)
            self.assertEqual(stable,score.journal.fingerprint(path/"stable.jsonl"))
            log = path/"journal.jsonl"
            self.assertEqual(digest,score.journal.fingerprint(log))
            with log.open("a") as out:
                out.write('{"i":256')
            self.assertEqual(score.prefix(path,7811,known),(texts,digest,stable))
            log.write_text("".join(log.read_text().splitlines(True)[:255]))
            with self.assertRaisesRegex(ValueError,"incomplete"):
                score.prefix(path,7811,known)

    def test_a_single_changed_sample_rejects_the_exposure(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            known = prefix_fixture(path,7813)
            file = path/"stable.jsonl"
            entries = list(map(json.loads,file.read_text().splitlines()))
            self.assertEqual(len(entries),44)
            entries[-1]["samples"][1][1] = "changed"
            file.write_text("".join(json.dumps(r)+"\n" for r in entries))
            with self.assertRaisesRegex(ValueError,"unstable"):
                score.prefix(path,7813,known)

    def test_two_group_rotation_preserves_both_class_counts(self):
        for i in range(256):
            pattern = tuple(bool(i & 1<<j) for j in range(8))
            one,two = score.rotate(pattern,1),score.rotate(pattern,2)
            self.assertEqual(one,pattern[-1:]+pattern[:-1])
            self.assertEqual(two,pattern[-2:]+pattern[:-2])
            self.assertEqual(sum(one[::2]),sum(pattern[1::2]))
            self.assertEqual(sum(two[::2]),sum(pattern[::2]))
            self.assertEqual(sum(two[1::2]),sum(pattern[1::2]))

    def test_equal_schedule_must_reproduce_the_same_trace(self):
        stats = dict(mask=(True,False)*4,examples=20,trace="A")
        other = dict(stats,mask=(False,True)*4)
        repeat = dict(stats,trace="changed")
        with patch.object(score,"branch",side_effect=[(b,[]) for b in (stats,other,repeat)]):
            with self.assertRaisesRegex(ValueError,"replicate"):
                score.task(None,None,None,None,None,"A")

    def test_the_new_transfer_set_is_disjoint_from_practice(self):
        replies = dict.fromkeys(score.contrast.DISPLAYS,"d")
        before = score.scores(replies)
        self.assertEqual((len(replies),before["fresh"],before["practice"],before["new"]),(72,16,4,16))
        replies.update({s:score.contrast.expected(s) for s in score.contrast.FRESH})
        after = score.scores(replies)
        self.assertEqual((after["fresh"],after["practice"],after["new"]),(28,4,16))
        del replies[" "]
        with self.assertRaises(ValueError):
            score.scores(replies)
