"""H152. Check every completed desktop episode while later episodes are recorded."""
import argparse
import json
import os
from pathlib import Path
import time

from observatory import journal
from .audit import require
from . import context_replay as prior, layout_study as lab, terminal_audit as k


def identity(run,rows):
    return dict(episode=prior.cue_replay.identity(run,rows),source=journal.fingerprint(Path(__file__)),
                independent=journal.fingerprint(Path(prior.__file__)))


def collect(root,dest,follow):
    study = lab.verify(root)
    folder = root/"tests"
    require(not dest.resolve().is_relative_to(root.resolve()), "private target")
    dest.mkdir(exist_ok=True)
    with (folder/"journal.jsonl").open() as stream:
        for arm,part,i,task,cue in lab.schedule():
            while True:
                meta = k.read(folder/"meta.json")
                require(meta["study"]==journal.fingerprint(root/"study.json") and
                        (meta["protocol"],meta["role"])==("H152","tests"), "manifest")
                if len(meta["runs"]) > i:
                    break
                require(follow and not meta.get("completed"), "missing batch")
                time.sleep(2)
            run = meta["runs"][i]
            require((run["first"],run["arm"],run["part"],run["count"])==(6*i,arm,part,6), "branch")
            rows = [json.loads(stream.readline()) for _ in range(6)]
            require(all((r["i"],r["cue"],r["task"])==(6*i+j,cue,task) for j,r in enumerate(rows)), "sequence")
            out = dest/f"{i}.json"
            info = identity(run,rows)
            if out.exists():
                require(k.read(out)["identity"]==info, "archive changed")
            else:
                peak = k.replay(root,"tests",study,dict(runs=[run]),[None]*(i*6)+rows)
                check = prior.check(root,"tests",run,rows)
                journal.store(out,dict(identity=info,peak=peak,check=check))
            print("verified",i,arm,part,flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("--follow",action="store_true")
    args = cli.parse_args()
    collect(args.archive.resolve(),args.output.resolve(),args.follow)
