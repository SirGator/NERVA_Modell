"""E13 post hoc. Verify the three early recovery estimates with actual frozen executable probes."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_compare, grid_audit, grid_compare, grid_score, marker_compare
from . import mixed_score, revision_score, stop_birth
from .audit import require
from .lesson import process


def verify(rows,expected,view):
    require([r["cue"] for r in rows]==view,"wrong probe order")
    for key in "ad":
        row = rows[view.index(key)]
        require(dict(sent=row["sent"],drive=row["net"]["drive"])==expected[key],
                "different identity reading")


def measure(task):
    lab,name,pair,rec,texts,case,folder = task
    p = lab/"13/scale"/name/stop_birth.label(*pair)
    reference = lab/"13/recovery"/name/p.name
    branch = case["branches"]["V"]
    original = marker_compare.load(reference/"V.json.gz",branch["trace"])[0]
    source = p/"M.nvm"
    parent = case["initial"]
    require(original["step"]==4 and case["source"]==journal.fingerprint(p/"results.json")
            and case["before"]["replies"]["d"]=="a","invalid starting point")
    run = partial(process,field=pair)
    view = grid_audit.probes(rec.seed)
    records,tests = [],{}
    folder.mkdir(parents=True)
    for end in range(1,5):
        target = folder/f"V-{end}.nvm"
        row, = revision_score.free(rec,source,target,run,"V",end-1,end,[],offset=260)
        require(journal.fingerprint(source)==parent and row==original["free"][end-1],"changed free trajectory")
        parent = journal.fingerprint(target)
        tests[str(end)],blind = grid_score.probe(rec,texts,target,run,260+end)
        require(parent==journal.fingerprint(target),"blind probe changed state")
        verify(blind,branch["series"][end-1],view)
        records.append(dict(step=end,free=row,blind=blind,sha256=parent))
        source = target
    require(parent==original["sha256"] and blind==original["blind"],"different fourth test")
    first = next((i for i in range(1,5) if tests[str(i)]["replies"]["d"]=="d"),None)
    require(first==branch["onset"]["first"],"wrong correction time")
    path = folder/"early.json.gz"
    journal.store(path,records)
    return dict(seed=rec.seed,hidden=pair[0],wiring=pair[1],trace=journal.fingerprint(path),
                first=first,tests=tests)


def run(lab,dest,jobs):
    require(1<=jobs<=8 and not dest.exists(),"invalid job count or existing output")
    anchor = lab/"13/recovery/results.json"
    recovery = json.loads(anchor.read_text())
    require(recovery["comparison"]==journal.fingerprint(lab/"13/comparison.json"),"different E13 comparison")
    tasks = []
    with TemporaryDirectory() as temp:
        for name in mixed_score.NAMES:
            rec,texts,_ = grid_score.inputs(lab,name,Path(temp)/name)
            for pair in reversed(stop_birth.PAIRS):
                case, = [c for c in recovery["cases"] if (c["seed"],c["hidden"],c["wiring"])==(rec.seed,*pair)]
                folder = dest/name/stop_birth.label(*pair)
                tasks.append((lab,name,pair,rec,texts,case,folder))
        with ProcessPoolExecutor(max_workers=jobs) as pool:
            cases = list(pool.map(measure,tasks))
    tests = {t:contrast_compare.total(grid_compare.count(c["tests"][str(t)]) for c in cases) for t in range(1,5)}
    report = dict(post_hoc=True,recovery=journal.fingerprint(anchor),cases=cases,tests=tests,
                  first=Counter(str(c["first"]) for c in cases))
    journal.store(dest/"results.json",report)
    print(report["first"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("dest",type=Path)
    parser.add_argument("--jobs",type=int,default=5)
    args = parser.parse_args()
    os.umask(0o077)
    run(args.lab.resolve(),args.dest.resolve(),args.jobs)
