"""H136. Privately replay completed independent cases, then bind each to the final manifest.

A completed run is published atomically in meta.json after the model has
closed and the images have been written. One receipt covers exactly five
sensor/feedback pairs, the original trace and the entire saved state.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import time
from observatory import journal
from .audit import require
from . import cue_build as build, cue_study as lab, terminal_audit as k


def identity(run, rows):
    return sha256(journal.compact([run,rows]).encode()).hexdigest()


def validate(study, run, rows, trial):
    arm, ep = divmod(trial, len(lab.CUES))
    name = build.ARMS[arm]
    require((run["first"],run["count"],run["binary"],run["old"],run["before"],run["tick"],run["save"]) ==
            (trial*5,5,build.program(name),"start.nvm",study["parent"]["sha256"],build.START,
             f"tests/states/{name}-{ep}.nvm"), "replay source")
    require(len(rows) == 5 and all(r["i"]==trial*5+i and r["trial"]==trial for i,r in enumerate(rows)),
            "incomplete trial")


def replay(root, target, follow):
    study = build.verify(root)
    folder = root/"tests"
    require(not target.resolve().is_relative_to(root.resolve()), "private receipt folder")
    target.mkdir(exist_ok=True)
    total = len(list(lab.schedule()))
    with (folder/"journal.jsonl").open() as stream:
        for trial in range(total):
            while True:
                meta = k.read(folder/"meta.json")
                require(meta["study"]==journal.fingerprint(root/"study.json") and meta["protocol"]=="H136", "archive")
                if len(meta["runs"]) > trial:
                    break
                require(follow and not meta.get("completed"), "missing completed run")
                time.sleep(2)
            run = meta["runs"][trial]
            rows = [json.loads(stream.readline()) for _ in range(5)]
            validate(study,run,rows,trial)
            dest = target/f"{trial}.json"
            digest = identity(run,rows)
            if dest.exists():
                require(k.read(dest)["history"]==digest, "changed case")
                continue
            peak = k.replay(root,"tests",study,dict(runs=[run]),[None]*(trial*5)+rows)
            journal.store(dest,dict(trial=trial,history=digest,after=run["after"],peak=peak,
                          source=journal.fingerprint(Path(__file__))))
    print("verified",total,"cases",flush=True)


def receipts(folder, runs, rows):
    require(len(runs)==108 and len(rows)==540, "incomplete study")
    peak=0
    for i,run in enumerate(runs):
        report = k.read(folder/f"{i}.json")
        require((report["source"],report["trial"],report["after"],report["history"]) ==
                (journal.fingerprint(Path(__file__)),i,run["after"],identity(run,rows[5*i:5*i+5])),
                "divergent sealed trace")
        peak=max(peak,report["peak"])
    return peak


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("target",type=Path)
    cli.add_argument("--follow",action="store_true")
    args=cli.parse_args()
    replay(args.archive.resolve(),args.target.resolve(),args.follow)
