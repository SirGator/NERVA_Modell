"""H171. Verify live training and tests against the plan, camera and complete model."""
import argparse
import os
import subprocess

import numpy as np
from pathlib import Path

from observatory import journal
from .audit import require
from .cue_prepare import luma
from . import clause_audit as previous, context_audit, duration_audit, duration_replay
from . import order_audit, route_audit, tail_motor, terminal_audit as k
from . import variety_study as lab, variety_path as path
from .hundred import GIB
from .long_audit import checked_lines
from .trace_audit import compare_prompt


def video(folder,camera,bands,spans):
    """Match the displayed text to the visually inspected setup during each trial."""
    clock = k.h.lines(folder/"clock.jsonl")
    selected = {}
    for task,start,end in spans:
        ids = [r["frame"] for r in clock if start<=r["captured"]<=end]
        require(ids and ids[0] not in selected,"missing footage")
        for i in range(ids[0],ids[-1]+1):
            selected[i] = task
    values = {i:luma(bands[i]) for i in set(selected.values())}
    worst = 0
    exceptions = []
    # After the first training audit failed, inspect the only outlier.
    # No relaxation for any other recording or any discriminating pixel.
    options = {t:luma(bands[t]) for t in lab.desk.INDICES}
    cmd = ["ffmpeg","-v","error","-nostdin","-xerror","-threads","2","-i",folder/"guest.mp4",
           "-filter_threads","1","-vf","crop=1280:55:0:80:exact=1,extractplanes=y",
           "-pix_fmt","gray","-f","rawvideo","-"]
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for i in range(camera["frames"]):
            raw = proc.stdout.read(1280*55)
            require(len(raw)==1280*55,"short movie")
            if i in selected:
                error = np.abs(np.frombuffer(raw,np.uint8)-values[selected[i]])
                worst = max(worst,int(error.max()))
                if error.max() > 24:
                    target = values[selected[i]]
                    pixel = (114-80)*1280+233
                    sample = np.frombuffer(raw,np.uint8)
                    require(folder.name == "train" and i == 1200 and selected[i] == 36
                            and journal.fingerprint(folder/"guest.mp4") ==
                            "c0a3ae6d424ff73ca7b41cbe0e72a32f54d371bf8bbc6689f6586edce22e5de6"
                            and np.flatnonzero(error > 24).tolist() == [pixel]
                            and all(v[pixel] == 59 for v in options.values()) and sample[pixel] == 93,
                            "task band video discrepancy")
                    alternative = min(int(np.abs(sample-v).max()) for t,v in options.items() if t != selected[i])
                    require(alternative > 2*worst, "ambiguous task")
                    exceptions.append(dict(frame=i,x=233,y=114,expected=59,actual=93,alternative=alternative))
        require(not proc.stdout.read(1) and not proc.wait(),"video failure")
    camera.update(compared=len(selected),max_error=worst,exceptions=exceptions)
    print("camera",folder.name,camera,flush=True)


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
    require(base in (34,38), "wording")
    normalized = [dict(t,task=t["task"]-base+34) for t in group]
    return dict(previous.quartet(normalized),base=base)


def scores(folder, batches):
    trials = [(duration_audit.score(c,b),b) for c,b in zip(lab.schedule(),batches,strict=True)]
    pairs = [duration_audit.paired(folder,a,b) for a,b in zip(trials[::2],trials[1::2],strict=True)]
    groups = []
    for arm in lab.ARMS:
        for cue in "wx":
            for base in (34,38):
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


def controls(root,rows,endpoints):
    branches = {a:[r for r in rows if r["arm"] == a] for a in lab.ARMS}
    taps = [[r["external"] for r in seq] for seq in branches.values()]
    require(len(taps[0]) == 96 and all(t == taps[0] for t in taps), "unbalanced demonstrations")
    same = [a["sensor"] == b["sensor"] for a,b in zip(branches["varied"],branches["frozen"],strict=True)]
    baseline = k.read(root.parent/"setup-H169/course.json")["results"]["lag-matched"]["learn"]["endpoint"]
    reference = root.parent/"setup-H169/lag-matched-learn.nvm"
    require(journal.fingerprint(reference) == baseline, "H169 reference")
    return dict(identical_inputs=sum(same),taps=sum(map(bool,taps[0])),
                repeat_equal=endpoints["train/states/repeat-0.nvm"]["sha256"] == baseline)


def audit(root,phase):
    study = lab.verify(root)
    folder = root/phase
    prepared,bands = lab.setup(root)
    meta = k.read(folder/"meta.json")
    train = phase == "train"
    if train:
        entries = prepared["entries"]
        prep = k.camera(root/"setup",prepared["clock"],entries[0]["end"],entries[-1]["end"])
        video(root/"setup",prep,bands,[(t["index"],t["end"],t["end"]+350000) for t in entries])
        parent = order_audit.endpoint(root,dict(save="start.nvm",after=study["artifacts"]["start.nvm"],
                                                tick=lab.START,count=0,pending=[]))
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
    require((meta["protocol"],meta["role"],meta["iso"]) == ("H171",phase,study["iso"]) and meta["completed"]
            and prepared["completed"] <= meta["created"] and meta["lessons"] == expected
            and meta["setup"] == study["setup"] and meta["study"] == journal.fingerprint(root/"study.json")
            and sorted(meta["devices"]) == k.DEVICES and meta["sources"] == study["sources"], "recording")
    require(meta["hashes"] == {p:journal.fingerprint(folder/p) for p in
            ("guest.mp4","journal.jsonl","actions.jsonl","clock.jsonl")}, "files")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    events = k.Events(folder,meta["clock"])
    last,peak,first = meta["clock"],0,0
    endpoints,paths = {},{}
    exe = tail_motor.verified(root.parent/"setup-H144")
    for run,condition in zip(meta["runs"],lab.runs(phase),strict=True):
        require(run["first"] == first, "range")
        seq = rows[first:first+run["count"]]
        last,peak,end = verify_run(folder,run,seq,condition,study,parents[run["old"]],events,last,peak)
        first += len(seq)
        endpoints[run["save"]] = end
        paths[run["save"]] = path.check(root,phase,run,seq,exe)
        print("checked",run["save"],first,flush=True)
    events.finish()
    require(first == len(rows) == 384 and len(endpoints) == (4 if train else 64)
            and set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "extent")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"] == len(rows), "task visibility")
    batches = [rows[i:i+6] for i in range(0,len(rows),6)]
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,[(s[0]["task"],s[0]["t"],s[-1]["captured"]) for s in batches])
    background = previous.surface(folder,[(None,s) for s in batches])
    arms = {a:k.totals([r for r in rows if r["arm"] == a]) for a in lab.ARMS}
    extra = dict(controls=controls(root,rows,endpoints)) if train else scores(folder,batches)
    print("screen",background,flush=True)
    print(extra.get("controls"),flush=True)
    for g in extra.get("quartets",[]):
        print(g["arm"],g["cue"],g["base"],g["responses"],g["hits"],flush=True)
    measured = k.replay(root,phase,study,meta,rows)
    out = dict(protocol="H171",role=phase,manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),path=journal.fingerprint(Path(path.__file__)),
               arms=arms,peak_acquisition=peak,camera=camera,screens=screens,windows=len(rows),trials=len(batches),
               endpoints=endpoints,replayed=True,peak=measured,paths=paths,surface=background,**extra)
    journal.store(folder/"audit.json",out)
    print("passed",flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    args = cli.parse_args()
    audit(args.archive.resolve(),args.phase)
