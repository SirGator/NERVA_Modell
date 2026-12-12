"""H136. Validate sensory history, native spikes and feedback-dependent inhibition per closed trial."""
import argparse
import json
import os
from pathlib import Path
import time
import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from . import cue_build as build, cue_replay, pool_check as optical, phase_check
from .letter_optics import sensor
from .local_build import MAGIC
from .local_check import history
from .local_pattern import observe, patterns
from .terminal_audit import PORTS, read


def initial(root, study):
    old = root/"start.nvm"
    state = history(old,build.START)
    optics = optical.checkpoint(old,study["parent"]["sha256"],MAGIC["coupled"].encode(),build.START)
    return state, (*optics,None), optical.fanout().ravel().tolist()


def verify(root, origin, run, rows):
    (model, last, start_spikes), source, fan = origin
    spikes = start_spikes.copy()
    folder = root/"tests"
    finish = root/run["save"]
    tick = run["tick"]+32*len(rows)
    final = optical.checkpoint(finish,run["after"],MAGIC["coupled"].encode(),tick)
    saved, image, counts = history(finish,tick)
    require(np.array_equal(model.w,saved.w), "learning during test")
    damped = run["arm"] in ("damped","quiet")
    coupled = run["arm"] != "muted"
    images = {}
    prev = run["previous"]
    changes = []
    for r in rows:
        require(prev==r["executed"], "previous tap")
        frame = sensor(folder,r)
        images[r["image"],r["sensor"]] = sensory_audit.features(frame,optical.SIDE)["gray"]
        grid = frame.sum(2,dtype=np.int16)
        copied = PORTS.index(prev[0]) if prev else None
        local = observe(model,patterns(last,grid),copied,False)
        if damped and copied is not None:
            local["drive"][copied] -= 128
            if copied in local["fired"] and local["drive"][copied]<8:
                local["fired"].remove(copied)
                changes.append(r["i"])
        require(r["net"]["local"]==dict(local,coupled=coupled),f"association error at {r['i']}")
        for i in local["fired"]:
            spikes[i]+=1
        for sub,b in enumerate(r["net"]["bins"]):
            require(b["copy"]==[sub==0 and prev==[k] for k in PORTS] and
                    b["relay"]==[int(coupled and 1<=sub<=8 and i in local["fired"]) for i in range(len(PORTS))],
                    "copy or delayed motor input")
        last,prev = grid,r["sent"]
    require(np.array_equal(image,last) and prev==run["pending"] and counts==spikes, "checkpoint")
    data = phase_check.sensory("poisson",rows,run["tick"],source,(*final,None),lambda a,b:images[a,b],fan)
    return dict(blocked=changes,counts=counts,**data)


def collect(root, dest, follow):
    study = build.verify(root)
    folder = root/"tests"
    require(not dest.resolve().is_relative_to(root.resolve()), "private target")
    dest.mkdir(exist_ok=True)
    state = initial(root,study)
    with (folder/"journal.jsonl").open() as stream:
        for i in range(108):
            while True:
                meta = read(folder/"meta.json")
                require(meta["study"]==journal.fingerprint(root/"study.json"), "recording changed")
                if len(meta["runs"])>i:
                    break
                require(follow and not meta.get("completed"), "no next case")
                time.sleep(2)
            run = meta["runs"][i]
            rows = [json.loads(stream.readline()) for _ in range(5)]
            cue_replay.validate(study,run,rows,i)
            path = dest/f"{i}.json"
            digest = cue_replay.identity(run,rows)
            if path.exists():
                require(read(path)["history"]==digest,"changed trial")
                continue
            result = verify(root,state,run,rows)
            journal.store(path,dict(trial=i,source=journal.fingerprint(Path(__file__)),history=digest,
                                     after=run["after"],**result))
            print(i,run["arm"],result["planes"],result["blocked"],flush=True)


def receipts(folder,runs,rows):
    require(len(runs)==108 and len(rows)==540,"incomplete study")
    data = []
    for i,run in enumerate(runs):
        report = read(folder/f"{i}.json")
        require((report["source"],report["trial"],report["after"],report["history"]) ==
                (journal.fingerprint(Path(__file__)),i,run["after"],cue_replay.identity(run,rows[5*i:5*i+5])),
                "changed sensory history")
        data.append(report)
    return data


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("target",type=Path)
    cli.add_argument("--follow",action="store_true")
    args=cli.parse_args()
    collect(args.archive.resolve(),args.target.resolve(),args.follow)
