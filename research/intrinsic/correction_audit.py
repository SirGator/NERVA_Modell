"""H174. Verify live training and tests against the plan, camera and complete model."""
import argparse
import os
import subprocess

import numpy as np
from pathlib import Path

from observatory import journal
from .audit import require
from .cue_prepare import luma
from . import clause_audit as previous, context_audit, duration_audit, duration_replay
from . import order_audit, route_audit, terminal_audit as k
from . import correction_study as lab, correction_replay as path, correction_predict as predict
from .hundred import GIB
from .long_audit import checked_lines
from .trace_audit import compare_prompt



def setup_video(folder,camera,bands,spans):
    """Report the original calibration failure and check the isolated codec error separately."""
    try:
        previous.video(folder,camera,bands,spans)
    except ValueError as exc:
        require(str(exc) == "task band video discrepancy" and camera["max_error"] == 29 and
                journal.fingerprint(folder/"guest.mp4") ==
                "03173e90158946fc05b250ba89d2452a535ead2541144e4dedd04dc7f40904bb",
                "unreviewed calibration video")
    else:
        camera["strict"] = True
        return
    times = k.h.lines(folder/"clock.jsonl")
    frames = {}
    for task,start,end in spans:
        ids = [r["frame"] for r in times if start <= r["captured"] <= end]
        for i in range(ids[0],ids[-1]+1):
            frames[i] = task
    values = {t:luma(bands[t]) for t in lab.desk.INDICES}
    cmd = ["ffmpeg","-v","error","-nostdin","-xerror","-threads","2","-i",folder/"guest.mp4",
           "-filter_threads","1","-vf","crop=1280:55:0:80:exact=1,extractplanes=y",
           "-pix_fmt","gray","-f","rawvideo","-"]
    outliers = []
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for i in range(camera["frames"]):
            raw = proc.stdout.read(1280*55)
            require(len(raw) == 1280*55, "short calibration video")
            if i not in frames:
                continue
            t = frames[i]
            sample = np.frombuffer(raw,np.uint8)
            err = np.abs(sample-values[t])
            alternative = min(int(np.abs(sample-v).max()) for task,v in values.items() if task != t)
            require(alternative > 2*int(err.max()), "ambiguous calibration")
            for j in np.flatnonzero(err > 24):
                outliers.append([i,t,int(j%1280),int(j//1280)+80,int(values[t][j]),int(sample[j]),alternative])
        require(not proc.stdout.read(1) and not proc.wait(), "calibration decode")
    require(len(frames) == camera["compared"] and len(outliers) == 1 and
            outliers[0][:6] == [600,44,15,93,232,203], "unreviewed calibration errors")
    camera.update(strict=False,reviewed=outliers)
    print("calibration",camera,flush=True)


def verify_run(folder, run, rows, condition, study, parent, events, last, peak):
    phase,root = folder.name,folder.parent
    train = phase == "train"
    arm,part,episodes = condition
    old,before,tick,binary = lab.origin(root,study,phase,arm)
    require((run["old"],run["before"],run["tick"],run["previous"],run["binary"]) ==
            (old,before,tick,[],binary) and (parent["sha256"],parent["tick"],parent["last_action"]) ==
            (before,tick,[]) and (run["arm"],run["part"],run["save"],run["count"]) ==
            (arm,part,f"{phase}/states/{arm}-{part}.nvm",6*len(episodes)), "branch history")
    guard,proc = run["budget"],run["info"]
    require(guard["previous_peak"] == peak and guard["raw_bytes"] == 46*k.N and
            guard["reserve"] == max(46*k.N+GIB,peak+256*2**20) and guard["disk"] >= 88*k.N+4*GIB and
            guard["available"] >= guard["reserve"]+6*GIB and 0 < proc["peak"] < guard["reserve"] and
            proc["bytes"] == (root/run["save"]).stat().st_size, "memory guard")
    require(proc["header"] == dict(n=k.N,tick=tick,seed=71) and last <= proc["start"] <= proc["ready"]
            and rows[-1]["captured"] <= proc["saving"] <= proc["finished"], "execution clock")
    core,ever,when = parent["core"],parent["ever"],proc["ready"]
    for j,(task,cue,again) in enumerate(episodes):
        batch = rows[j*6:j*6+6]
        trial = run["first"]//6+j
        if train:
            context_audit.pictures(batch,True,again)
            for s,r in enumerate(batch):
                demo = cue if s == 0 or (s == 2 and again) else (
                       ["backspace"] if s == 1 or (s == 3 and again) else [])
                require((r["i"],r["arm"],r["trial"],r["episode"],r["task"],r["slot"],r["cue"],
                         r["role"],r["external"],r["sent"],r["executed"]) ==
                        (trial*6+s,arm,trial,j,task,s,cue,"observe",demo,[],[]), "passive teaching")
            require(not run["pending"], "spurious feedback")
        else:
            c = lab.Case(arm,part,task,cue[0],1,1)
            duration_replay.validate(c,trial,trial*6,run,batch)
        events.event("restore",[trial,0,task],when,batch[0]["t"])
        for keys,_ in lab.desk.taps(task):
            events.tap(keys,when,batch[0]["t"])
        wait = 2_500_000 if task >= 38 else 550_000
        events.event("handover",[trial,0,"observe"],events.last+wait,batch[0]["t"])
        for r in batch:
            require(when <= r["t"] <= r["decided"] <= r["released"] <=
                    r["captured"]-(480000 if r["sent"] == ["ret"] else 200000), "window clock")
            if r["external"] or r["sent"]:
                events.tap(r["external"] or r["sent"],r["decided"],r["released"],
                           "demo" if r["external"] else "neuronal")
            core,ever = route_audit.check_net(r,tick,core,ever,True,shape=lab.lab.build.SHAPE,relay=True)
            when,tick = r["captured"],tick+32
    end = order_audit.endpoint(root,run)
    require((end["weights"],end["core"],end["ever"]) == (parent["weights"],core,ever), "checkpoint")
    return proc["finished"],max(peak,proc["peak"]),end


def quartet(base, group):
    require(base in (34,38,42), "wording")
    normalized = [dict(t,task=t["task"]-base+34) for t in group]
    return dict(previous.quartet(normalized),base=base)


def scores(folder, batches):
    trials = [(duration_audit.score(c,b),b) for c,b in zip(lab.schedule(),batches,strict=True)]
    pairs = [duration_audit.paired(folder,a,b) for a,b in zip(trials[::2],trials[1::2],strict=True)]
    groups = []
    for arm in lab.ARMS:
        for cue in "pz":
            for base in (34,38,42):
                records = [t for t,_ in trials if t["arm"] == arm and t["cue"] == cue
                           and base <= t["task"] < base+4]
                g = quartet(base,records)
                seq = [batches[j] for j in g["trials"]]
                def contrast(i,j):
                    diff = compare_prompt(folder,seq[i],seq[j])
                    require(all(diff["inside"]), "missing text contrast")
                    return dict(tasks=[base+i,base+j],**diff)
                groups.append(dict(g,contrasts=[contrast(0,3),contrast(1,2)],
                                   same_request=[contrast(0,2),contrast(1,3)]))
    return dict(pairs=pairs,quartets=groups)


def controls(rows):
    branches = {a:[r for r in rows if r["arm"] == a] for a in lab.TRAIN}
    taps = [[r["external"] for r in seq] for seq in branches.values()]
    require(len(taps[0]) == 48 and all(t == taps[0] for t in taps), "unbalanced demonstrations")
    same = [a["sensor"] == b["sensor"] for a,b in zip(branches["correct"],branches["frozen"],strict=True)]
    return dict(identical_inputs=sum(same),taps=sum(map(bool,taps[0])))


def compare(root,batches,prediction):
    record = k.read(prediction)
    require(record == predict.predict(root), "forecast changed")
    values,seen = [],{}
    for c,seq in zip(lab.schedule(),batches,strict=True):
        expected = predict.lookup(record,c.arm,c.task)
        obs = seq[1]["net"]["dendritic"]["current"]
        p = k.PORTS.index(c.cue)
        values.append(dict(trial=seq[0]["trial"],matches=sum(x == y for x,y in zip(expected,obs,strict=True)),
                           expected=expected[p],observed=obs[p],first=seq[2]["sent"]))
        seen[c.arm,c.task,c.cue] = seq
    paired = []
    for task in lab.desk.INDICES:
        for cue in "pz":
            a,b = (seen[arm,task,cue] for arm in ("correct","linear"))
            # Compare input and every upstream measurement through the first different action.
            # Later frames may contain different letters.
            for j,(u,v) in enumerate(zip(a,b,strict=True)):
                require(u["executed"] == v["executed"] and u["sensor"] == v["sensor"] and
                        lab.prior.course.passive_network.upstream(u["net"]) ==
                        lab.prior.course.passive_network.upstream(v["net"]), "different upstream prefix")
                if u["sent"] != v["sent"]:
                    break
            else:
                j = None
            paired.append(dict(task=task,cue=cue,first_difference=j))
    return dict(prediction=journal.fingerprint(prediction),currents=values,paired=paired)


def audit(root,phase,setup):
    study = lab.verify(root)
    folder = root/phase
    prepared,bands = lab.setup(root)
    meta = k.read(folder/"meta.json")
    train = phase == "train"
    if train:
        entries = prepared["entries"]
        prep = k.camera(root/"setup",prepared["clock"],entries[0]["end"],entries[-1]["end"])
        setup_video(root/"setup",prep,bands,[(t["index"],t["end"],t["end"]+350000) for t in entries])
        parent = order_audit.endpoint(root,dict(save="start.nvm",after=study["artifacts"]["start.nvm"],
                                                tick=lab.START,count=0,pending=[]))
        require(parent == study["parent"], "parent counters")
        parents = {"start.nvm":parent}
        expected = study["training"]
    else:
        prior = k.read(root/"train/audit.json")
        expected = journal.fingerprint(root/"train/meta.json")
        require(prior["replayed"] and prior["manifest_sha256"] == expected
                and prior["source"] == journal.fingerprint(Path(__file__))
                and prior["path"] == journal.fingerprint(Path(path.__file__))
                and k.read(root/"train/meta.json")["completed"] <= meta["created"], "training provenance")
        parents = prior["endpoints"]
    require((meta["protocol"],meta["role"],meta["iso"]) == ("H174",phase,study["iso"]) and meta["completed"]
            and prepared["completed"] <= meta["created"] and meta["lessons"] == expected
            and meta["setup"] == study["setup"] and meta["study"] == journal.fingerprint(root/"study.json")
            and sorted(meta["devices"]) == k.DEVICES and meta["sources"] == study["sources"], "recording")
    require(meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
            ("guest.mp4","journal.jsonl","actions.jsonl","clock.jsonl")}, "files")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    events = k.Events(folder,meta["clock"])
    last,peak,first = meta["clock"],0,0
    endpoints,paths = {},{}
    measured = 0
    receipts = setup/("receipts-"+phase)
    for i,(run,condition) in enumerate(zip(meta["runs"],lab.runs(phase),strict=True)):
        require(run["first"] == first, "range")
        seq = rows[first:first+run["count"]]
        last,peak,end = verify_run(folder,run,seq,condition,study,parents[run["old"]],events,last,peak)
        first += len(seq)
        endpoints[run["save"]] = end
        receipt = k.read(receipts/f"{i}.json")
        require(receipt["identity"] == path.identity(study,run,seq) and receipt["peak"] > 0
                and journal.fingerprint(root/run["old"]) == run["before"], "replay identity")
        measured = max(measured,receipt["peak"])
        paths[run["save"]] = receipt["verified"]
        print("checked",run["save"],first,flush=True)
    events.finish()
    require(first == len(rows) == (144 if train else 576) and len(endpoints) == (3 if train else 96)
            and set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "extent")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"] == len(rows), "task visibility")
    batches = [rows[i:i+6] for i in range(0,len(rows),6)]
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    previous.video(folder,camera,bands,[(s[0]["task"],s[0]["t"],s[-1]["captured"]) for s in batches])
    background = previous.surface(folder,[(None,s) for s in batches])
    arms = {a:k.totals([r for r in rows if r["arm"] == a]) for a in (lab.TRAIN if train else lab.ARMS)}
    extra = (dict(controls=controls(rows)) if train else
             dict(scores(folder,batches),comparison=compare(root,batches,setup/"prediction.json")))
    print("screen",background,flush=True)
    print(extra.get("controls"),flush=True)
    for g in extra.get("quartets",[]):
        print(g["arm"],g["cue"],g["base"],g["responses"],g["hits"],flush=True)
    out = dict(protocol="H174",role=phase,manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),path=journal.fingerprint(Path(path.__file__)),
               arms=arms,peak_acquisition=peak,camera=camera,screens=screens,windows=len(rows),trials=len(batches),
               endpoints=endpoints,replayed=True,peak=measured,paths=paths,surface=background,**extra)
    if train:
        out["calibration"] = prep
    journal.store(folder/"audit.json",out)
    print("passed",flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("setup",type=Path)
    args = cli.parse_args()
    audit(args.archive.resolve(),args.phase,args.setup.resolve())
