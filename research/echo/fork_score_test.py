"""E15. Check input identity and restart at a completed arm without exposing blind answers."""
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from . import fork, fork_score as score


def net(i):
    start = i*score.revision_score.WINDOW
    return dict.fromkeys(score.FROZEN,0) | dict(start=start+1,end=start+score.revision_score.WINDOW,
                                               choice=0,views=[[],[],[]],consequence=[1])


def fixture(folder,seed):
    rows,samples = [],[]
    for i,c in enumerate(fork.probes(seed)):
        rows.append(dict(i=i,j=i,arm="Z",phase="blind",cue=c,example=None,feedback=None,
                         net=net(32+i),answer="a",sent="a",before="",after="",t=0,shown=3,
                         stimulus=c,demonstration=c))
        if c in fork.FRESH:
            samples.append(dict(cue=c,samples=[[1,c],[2,c],[3,c]]))
    for name,items in (("journal",rows),("stable",samples)):
        (folder/f"{name}.jsonl").write_text("".join(json.dumps(r)+"\n" for r in items))
    return {s:s for s in score.DISPLAYS if s not in fork.FRESH}


PAIR = (4096,101)


def setup(folder):
    source = folder/"base.nvm"
    source.write_text("32")
    binary = folder/"echo-span"
    binary.write_text("fixture")
    path = folder/"results.json"
    path.write_text("{}")
    texts = {s:s for s in score.DISPLAYS}
    rec = SimpleNamespace(seed=7811,layout="normal",table="ad",templates={None:"","a":"a","d":"d"},
                          effects={"a":[1],"d":[1]},files=texts,binary=binary,journal="prefix",stable="stable",
                          parents={PAIR:(source,score.journal.fingerprint(source),score.journal.fingerprint(path))})
    return rec,texts


@contextmanager
def process(binary,source,phase,save=None,*,lag=None,field=None):
    assert field==PAIR
    offset = int(source.read_text())
    j = 0
    def decide(before,after,cue,example):
        assert before==after==""
        if phase=="blind":
            assert save is None and cue==example and cue in fork.DISPLAYS
        elif phase=="lesson":
            assert cue in fork.TRAIN and lag==fork.LAGS[save.stem]
        else:
            assert phase=="free" and cue==example==""
        # Deliberately contrast every test choice with every teaching choice.
        return dict(choice=int(phase=="blind"),noise={"arrivals":[[net(offset+j)["start"]+10,1]]})
    def observe(answer):
        nonlocal j
        assert answer==("d" if phase=="blind" else "a")
        result = net(offset+j)
        result["choice"] = int(phase=="blind")
        j += 1
        return result
    yield decide,observe,0
    if save is not None:
        save.write_text(str(offset+j))


class ForkScoreTests(TestCase):
    def test_hash_only_full_z(self):
        for seed in (7811,7813):
            with TemporaryDirectory() as work:
                folder = Path(work)
                known = fixture(folder,seed)
                texts,info = score.prefix(folder,seed,known)
                self.assertEqual(len(texts),51)
                for key in ("journal","stable"):
                    self.assertEqual(info[key],score.journal.fingerprint(folder/f"{key}.jsonl"))
                with (folder/"journal.jsonl").open("a") as out:
                    out.write('{"i":44')
                self.assertEqual(score.prefix(folder,seed,known),(texts,info))
                with self.assertRaises(ValueError):
                    score.prefix(folder,seed,dict(known,a="different"))

    def test_no_incomplete_or_helped_baseline(self):
        with TemporaryDirectory() as work:
            folder = Path(work)
            for name in ("stable","journal"):
                known = fixture(folder,7811)
                path = folder/f"{name}.jsonl"
                lines = list(map(json.loads,path.read_text().splitlines()))
                path.write_text("".join(json.dumps(r)+"\n" for r in lines[:-1]))
                with self.assertRaises(ValueError):
                    score.prefix(folder,7811,known)
                if name=="stable":
                    lines[-1]["samples"][1][1] = "different"
                else:
                    lines[33]["example"] = "d"
                path.write_text("".join(json.dumps(r)+"\n" for r in lines))
                with self.assertRaises(ValueError):
                    score.prefix(folder,7811,known)

    def test_completed_and_interrupted_series_are_identical(self):
        with TemporaryDirectory() as work, patch.object(score,"process",process):
            folder = Path(work)
            rec,texts = setup(folder)
            a,b = folder/"first",folder/"resumed"
            score.series(rec,texts,PAIR,a)
            branch = score.branch
            def pause(*args):
                if args[4]=="AB":
                    raise InterruptedError
                return branch(*args)
            with patch.object(score,"branch",side_effect=pause), self.assertRaises(InterruptedError):
                score.series(rec,texts,PAIR,b)
            old = (b/"a.nvm").stat().st_mtime_ns
            self.assertEqual(tuple(json.loads((b/"progress.json").read_text())["branches"]),("K","A","B","a","b"))
            score.series(rec,texts,PAIR,b)
            self.assertEqual(old,(b/"a.nvm").stat().st_mtime_ns)
            self.assertEqual(sorted(f.name for f in a.iterdir()),sorted(f.name for f in b.iterdir()))
            for path in a.iterdir():
                self.assertEqual(path.read_bytes(),(b/path.name).read_bytes())
            stats = json.loads((b/"results.json").read_text())
            self.assertEqual(stats["baseline"]["fresh"],24)
            self.assertEqual(stats["branches"]["U"]["examples"],0)
            self.assertEqual(stats["branches"]["V"]["examples"],1)
            for arm,values in stats["branches"].items():
                self.assertEqual("60" in values["tests"],arm in fork.DELAY)
                self.assertEqual((b/f"{arm}-60.nvm").exists(),arm in fork.DELAY)
            self.assertEqual((b/"K.nvm").read_text(),"36")
            self.assertEqual((b/"a.nvm").read_text(),"37")
            self.assertEqual((b/"BA.nvm").read_text(),"38")
            self.assertEqual((b/"F.nvm").read_text(),"38")
            with patch.object(score,"process",side_effect=AssertionError):
                score.series(rec,texts,PAIR,b)
                (b/"A.nvm").write_text("38")
                with self.assertRaisesRegex(ValueError,"changed saved state"):
                    score.series(rec,texts,PAIR,b)

    def test_unindexed_partial_file_must_match(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            staging = path/"work"
            staging.mkdir()
            (path/"aa.nvm").write_bytes(b"old")
            (staging/"aa.nvm").write_bytes(b"new")
            with self.assertRaisesRegex(ValueError,"conflicting partial"):
                score.install(staging,path)
            self.assertEqual((path/"aa.nvm").read_bytes(),b"old")
